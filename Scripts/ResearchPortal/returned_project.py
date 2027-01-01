"""Repeat a colleague's downloaded Fig5 ZIP in an isolated native Designer."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import stat
import subprocess
from zipfile import ZipFile, ZIP_STORED

from desktop_integration import DesktopTemp, environment, private_runtime, uint64
from dispatch_integration import require, sha
from network_shared import (NESTED_NAMES, NESTED_SNAPSHOTS, SNAPSHOTS, TRACES,
                            api, check_signals, snapshot_digest)


def unpack(raw, ns, layout):
    # Never use an archive member name as a disk destination.
    require(type(ns) is int and ns in TRACES and layout in ("files", "nested"), "Unexpected Fig5 edition")
    nested = layout == "nested"
    names = sorted(NESTED_NAMES if nested else api.NAMES)
    expected = (NESTED_SNAPSHOTS if nested else SNAPSHOTS)[ns]
    require(len(raw) < 128 * 1024, "Unexpected ZIP size")
    with ZipFile(BytesIO(raw)) as archive:
        require(archive.namelist() == names, "Unexpected ZIP paths or order")
        for entry in archive.infolist():
            require(entry.filename == entry.orig_filename and entry.compress_type == ZIP_STORED and
                    0 < entry.file_size < 32768 and stat.S_IFMT(entry.external_attr >> 16) in (0, stat.S_IFREG),
                    "Unexpected ZIP item")
        data = {name: archive.read(name) for name in names}
    require(snapshot_digest(data) == expected, "File set differs from approved Fig5 measurement")
    return data


def run_designer(gui, data, trace):
    with DesktopTemp(prefix="nm-designer-copy-") as tmp:
        root = Path(tmp).resolve()
        home, instances = root / "gui", root / "instances"
        instances.mkdir(mode=0o700)
        (root / "ipc").mkdir(mode=0o700)
        env = environment(home, instances)
        env.update(NMSDK_PORTAL_TEST_HOME=str(home), NMSDK_TRAINING_LANGUAGE="ru", NMSDK_LAB_TEST="1")
        if os.name == "nt":
            env["QT_QPA_FONTDIR"] = str(Path(os.environ["SystemRoot"]) / "Fonts")
        exe = private_runtime(gui, home)
        project = home / "Returned Fig5"
        for name, body in data.items():
            dest = project / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            with dest.open("xb") as f:
                require(f.write(body) == len(body), "Short project copy")
        command = [exe, "--scenario", "designer", "--config", project / "project.ini",
                   "--start-calc", "--calc-time", "0.4", "--exit-after-calc"]
        proc = subprocess.run(command, env=env, cwd=exe.parent, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=100,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        require(proc.returncode == 0, f"Designer exit {proc.returncode}: {proc.stdout[-360:]}")
        require((home / "ui-test.ini").is_file() and sha(exe) == sha(gui), "Missing private profile or image changed")
        require(all((project / n).read_bytes() == body for n, body in data.items()), "Designer changed the source")
        result = check_signals(project / "StatisticLog", trace)
        return dict(result, unchanged=True, exit=proc.returncode, logSha256=sha256(proc.stdout).hexdigest())


def verify(browser, folder, gui):
    source = folder / (browser + ".json")
    report = json.loads(source.read_bytes())
    require(report["status"] == "passed" and report["browser"] == browser and len(report["runs"]) == 4 and
            len(report["downloads"]) == 8, "Missing browser trial")
    records = []
    for row in report["runs"]:
        ns, run, owner = row["ns"], row["id"], row["owner"]
        require(type(ns) is int and ns in TRACES and uint64(run) and uint64(owner) and
                row["state"] == "completed" and row["ticks"] == 3200, "Invalid run")
        primary = row["parentRun"] or run
        layout = "files" if row["parentRun"] else "nested"
        original, = [r for r in report["runs"] if r["id"] == primary]
        require(uint64(primary) and not original["parentRun"] and original["ns"] == ns and
                (primary == run or (row["parentOwner"] == original["owner"] and
                                    row["parentReceiptSha256"] == original["receiptSha256"])), "Wrong parent")
        both = [d for d in report["downloads"] if d["id"] == run]
        require(len(both) == 2 and len({d["reader"] for d in both}) == 2 and
                any(d["reader"] == owner for d in both), "Expected both readers")
        colleague, = [d for d in both if d["reader"] != owner]
        name = f"Fig5-Ns{ns}-{run}.zip"
        root = folder / browser
        for download in both:
            require(uint64(download["reader"]) and download["layout"] == layout and download["name"] == name and
                    download["owner"] == owner and download["ns"] == ns and
                    download["receiptSha256"] == row["receiptSha256"] and
                    download["archiveSha256"] == colleague["archiveSha256"] ==
                    sha(root / download["reader"] / name), "Download does not belong to this receipt")
        copy = root / colleague["reader"]
        data = unpack((copy / name).read_bytes(), ns, layout)
        digest = snapshot_digest(data)
        require(all(d["filesSha256"] == digest for d in both) and
                row["receiptSha256"] == report["files"][run]["receipt.json"] and
                all(sha256(body).hexdigest() == report["files"][run]["snapshot/" + path]
                    for path, body in data.items()), "Archive differs from the server input")
        trace = (copy / ("trace-" + primary + ".bin")).read_bytes()
        require(sha256(trace).hexdigest() == TRACES[ns], "Wrong primary trace")
        result = run_designer(gui, data, trace)
        records.append(dict(id=run, owner=owner, reader=colleague["reader"], ns=ns, layout=layout,
                            archive=colleague["archiveSha256"], receipt=row["receiptSha256"], **result))
    require({(r["ns"], r["layout"]) for r in records} == {(n, k) for n in (2, 3) for k in ("files", "nested")},
            "Incomplete test matrix")
    return dict(browser=browser, source=sha(source), designer=sha(gui), offscreen=True, human=False, runs=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--browser", choices=("chromium", "firefox"), required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--gui", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.browser, args.evidence.resolve(strict=True), args.gui.resolve(strict=True)),
                     indent=2, sort_keys=True))
