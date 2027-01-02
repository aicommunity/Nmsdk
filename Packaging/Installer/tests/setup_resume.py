"""Loopback only. Exercise a real setup process with inert data and inspect every byte range."""
import argparse
import json
from http.server import BaseHTTPRequestHandler
from pathlib import Path
import shutil
import ssl
import subprocess
import sys
import tempfile


TAG = '"version-a"'
CUT = 65536 + 137
# Malformed 206 metadata is paired with otherwise correct bytes. A checksum
# failure must not mask a client that accepts the wrong interval.
BAD = ("shift", "end", "total", "size", "no-size", "no-range", "two-ranges",
       "new-tag", "no-tag", "weak-tag", "two-tags", "encoded", "multipart", "empty-bad-range",
       "bad-prefix", "bad-tail")
RESTART = ("absent", "weak", "duplicate", "zero", "baseline")
FULL = ("replace", "ignore")


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def response(case, attempt, data, n):
    """Return HTTP status, headers and the exact body to send in this request."""
    total = len(data)
    if case == "probe":
        return 200, [("Content-Length", str(total))], data
    if case == "unrequested":
        return 206, [("Content-Length", str(total)), ("ETag", TAG),
                     ("Content-Range", f"bytes 0-{total - 1}/{total}")], data
    if attempt == 1:
        headers = [("Accept-Ranges", "bytes"), ("Content-Length", str(total))]
        if case != "absent":
            headers.append(("ETag", "W/" + TAG if case == "weak" else TAG))
        if case == "duplicate":
            headers.append(("ETag", TAG))
        part = data[:n]
        if case in (*FULL, "bad-prefix"):
            part = bytes([part[0] ^ 1]) + part[1:]
        return 200, headers, part
    if case in RESTART + FULL:
        return 200, [("Content-Length", str(total)), ("ETag", '"version-b"' if case == "replace" else TAG)], data
    if case == "unsatisfied":
        return 416, [("Content-Length", "0"), ("Content-Range", f"bytes */{total}")], b""
    start = n + int(case in ("shift", "empty-bad-range"))
    end = total - 1 - int(case == "end")
    interval = f"bytes {start}-{end}/{total + int(case == 'total')}"
    headers = []
    if case != "no-tag":
        headers.append(("ETag", {"new-tag": '"version-b"', "weak-tag": "W/" + TAG}.get(case, TAG)))
    if case == "two-tags":
        headers.append(("ETag", TAG))
    if case != "no-size":
        headers.append(("Content-Length", str(total - n + int(case == "size"))))
    if case != "no-range":
        headers.append(("Content-Range", interval))
    if case == "two-ranges":
        headers.append(("Content-Range", interval))
    if case == "encoded":
        headers.append(("Content-Encoding", "gzip"))
    if case == "multipart":
        headers.append(("Content-Type", "multipart/byteranges"))
    part = b"" if case == "empty-bad-range" else data[n:]
    if case == "bad-tail":
        part = part[:-1] + bytes([part[-1] ^ 1])
    if case == "exhausted":
        part = part[:-1]
    return 206, headers, part


def handler(case, key, data, n, log):
    class Download(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            attempt = len(log) + 1
            row = dict(path=self.path, tls=self.connection.version() if isinstance(self.connection, ssl.SSLSocket) else "",
                       range=self.headers.get_all("Range", []), validator=self.headers.get_all("If-Range", []),
                       encoding=self.headers.get_all("Accept-Encoding", []))
            log.append(row)
            if self.path != "/" + key or attempt > 2:
                self.send_error(404)
                return
            status, headers, chunk = response(case, attempt, data, n)
            row.update(status=status, headers=headers, bytesOffered=len(chunk))
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value)
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            try:
                self.wfile.write(chunk)
                self.wfile.flush()
                row["written"] = True
            except (OSError, ssl.SSLError):
                row["written"] = False  # Early refusal is allowed for incorrect responses.
    return Download


def trial(args, home, target, layout, medium, local_server, tls):
    # The disposable medium requires the canonical name even for InstallSetupLoopbackTest.
    image = home/("NeuroModelerSetup.exe" if sys.platform == "win32" else "NeuroModelerSetup")
    shutil.copyfile(args.setup, image)
    pin = medium(home/"01", 1, layout, target, image)
    lite, full = home/"01/Lite", home/"01/Full"
    index = json.loads((lite/"layout.json").read_bytes())
    require(tls.digest(lite/"layout.json") == pin == tls.digest(full/"layout.json") and
            tls.digest(args.setup) == index["setup"]["sha256"] == tls.digest(lite/image.name), "setup identity")
    scratch = home/"scratch"
    scratch.mkdir(mode=0o700)
    note = home/"Note"
    note.write_bytes(b"untouched")
    context = None
    if not args.loopback:
        tls.identity(home, args.openssl)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(home/"valid-chain.pem", home/"valid.key")
    report = dict(target=target, setup=tls.digest(args.setup), layout=pin, cases=[], trust=None)
    common = ["--json", "--target", target, "--approved", pin]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    def cli(mode, op, *more):
        proc = subprocess.run([args.setup, op, *common, *more], cwd=home, timeout=30,
                              capture_output=True, encoding="utf-8", creationflags=flags,
                              env=tls.transport_environment(home, mode))
        events = [json.loads(s) for s in proc.stderr.splitlines() if s.startswith("{")]
        return proc.returncode, json.loads(proc.stdout), [e for e in events if "package" in e]

    def run(case, mode, part="base", n=CUT):
        key = f"payload/{part}.zip"
        file = full/key
        data = file.read_bytes()
        total = len(data)
        if n < 0:
            n += total
        require(0 <= n < total and tls.digest(file) == index["parts"][part]["sha256"] and
                total == index["parts"][part]["size"], "source blob")
        root = home/("base" if part == "developer" else case)
        old = (root/"current").read_bytes() if part == "developer" else None
        op = "verify" if case == "probe" else "install" if part == "base" else "developer"
        requests = []
        with local_server(handler(case, key, data, n, requests), context) as url:
            code, result, events = cli(mode, op, "--medium", lite, "--mode", "lite", "--scratch", scratch,
                                       "--origin", pin + "=" + url, "--yes", *([] if op == "verify" else ["--root", root]))
        evidence = dict(case=case, part=part, clientTrust=mode, n=n, bytes=total, code=code, requests=requests,
                        transfers=events, error=result.get("error", ""), message=result.get("message", ""))
        print(json.dumps(evidence, sort_keys=True), flush=True)
        report["cases"].append(evidence)
        require(not list(scratch.iterdir()) and note.read_bytes() == b"untouched", "cleanup")
        require(all(r["tls"] in ("TLSv1.2", "TLSv1.3") if context else not r["tls"] for r in requests), "transport")
        require(all(r["path"] == "/" + key for r in requests), "wrong resource")
        require(all(e["package"] == key and e["total"] == total and 0 <= e["received"] <= total
                    for e in events), "wrong transfer")
        by_phase = lambda phase: [(e["attempt"], e["received"]) for e in events if e["phase"] == phase]
        if case == "probe":
            if code == 69:
                require(not result["ok"] and result["error"] == "unavailable" and not requests and
                        not by_phase("verified"), "TLS was not rejected before HTTP")
                return False
            require(code == 0 and result["ok"] and result["pin"] == pin and len(requests) == 1 and
                    by_phase("verified") == [(1, total)], "positive TLS control")
            return True

        if case == "unrequested":
            require(code == 65 and not result["ok"] and result["error"] == "changed" and
                    not by_phase("verified") and not root.exists() and len(requests) == 1 and
                    not requests[0]["range"], "unsolicited 206")
            return True
        require(len(requests) == 2 and requests[0]["written"] and requests[0]["bytesOffered"] == n, "interruption")
        require(not requests[0]["range"] and not requests[0]["validator"], "unsolicited range")
        offset = 0 if case in RESTART else n
        require(requests[1]["range"] == ([f"bytes={n}-"] if offset else []) and
                requests[1]["validator"] == ([TAG] if offset else []), "wrong continuation")
        if not args.baseline:
            require(all(r["encoding"] == ["identity"] for r in requests), "encoding")
        starts = [(1, 0), (2, offset)] + ([(2, 0)] if case in FULL else [])
        require(by_phase("retrying") == [(1, offset)] and by_phase("starting") == starts, "retry progress")
        if n:
            require(any(a == 1 and 0 < k <= n for a, k in by_phase("receiving")), "empty first attempt")
        expected = 65 if case in BAD else 69 if case in ("unsatisfied", "exhausted") else 0
        require(code == expected and result["ok"] is (not expected), f"{case} unexpected result {code}")
        if expected:
            require(result["error"] == ("changed" if expected == 65 else "unavailable") and
                    not by_phase("verified"), "unexpected acceptance")
            if case in ("bad-prefix", "bad-tail"):
                require("SHA-256" in result["message"], "whole-archive digest")
            require((root/"current").read_bytes() == old if old else not root.exists(), "installation changed")
        else:
            require(by_phase("verified") == [(2, total)] and result["pin"] == pin and
                    result["downloadBytes"] == total and requests[1]["written"], "final validation")
            if offset and case not in FULL:
                require(sum(r["bytesOffered"] for r in requests) == total, "downloaded prefix twice")
            checked, tree, _ = cli(mode, "check", "--root", root)
            require(checked == 0 and tree["ok"] and tree["pin"] == pin and
                    tree["developer"] is (part == "developer"), "installed content")
        return True

    if args.loopback:
        selected = "loopback"
    else:
        require(not run("probe", "none"), "unexpected initial trust")
        selected = next((mode for mode in (("explicit",) if args.test_ca else ("roots", "profile"))
                         if run("probe", mode)), None)
    report["trust"] = selected
    if selected:
        if args.baseline:
            run("baseline", selected)
        else:
            run("base", selected)
            run("first-byte", selected, n=1)
            run("last-byte", selected, n=-1)
            run("zero", selected, n=0)
            run("unrequested", selected, n=0)
            for case in ("weak", "absent", "duplicate", *FULL, *BAD, "unsatisfied", "exhausted"):
                run(case, selected)
            run("new-tag", selected, "developer", 17)
            run("addon", selected, "developer", 17)
    if not args.loopback:
        require(not run("probe", "none"), "test trust persisted")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("layout", "work", "setup", "report", "openssl"):
        parser.add_argument("--"+name, type=lambda s: Path(s).resolve(), required=name in ("setup", "work", "layout"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--loopback", action="store_true", help="Dedicated test-only HTTP binary")
    mode.add_argument("--test-ca", action="store_true", help="Dedicated Linux HTTPS test binary")
    parser.add_argument("--baseline", action="store_true", help="Original restart at byte zero, outside acceptance")
    args = parser.parse_args()
    require(not args.report or not args.report.exists(), "choose a new report")
    require(args.loopback or args.openssl, "use a local openssl")
    require(not args.test_ca or sys.platform.startswith("linux"), "Linux only")
    sys.path.insert(0, str(Path(__file__).parent))
    import lite
    import setup
    import setup_https
    sys.path.insert(0, str(args.layout))
    import layout
    targets = ("win-x64-qt5",) if sys.platform == "win32" else ("linux-x64-qt5", "linux-x64-qt6")
    rows = []
    for target in targets:
        with tempfile.TemporaryDirectory(prefix="range-", dir=args.work) as tmp:
            rows.append(trial(args, Path(tmp), target, layout, setup.medium, lite.local_server, setup_https))
    ready = all(row["trust"] for row in rows)
    status = ("baseline-only" if args.baseline else "passed") if ready else "no-isolated-trust"
    if args.report:
        with args.report.open("x", encoding="utf-8") as f:
            json.dump(dict(status=status, tests=rows), f, sort_keys=True, indent=2)
            f.write("\n")
    print(status)
    return 0 if ready else 1 if args.test_ca else 77


if __name__ == "__main__":
    sys.exit(main())
