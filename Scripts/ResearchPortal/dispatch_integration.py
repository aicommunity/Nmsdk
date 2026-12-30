"""Local integration test of the actual C++ portal, dispatcher and Fig5 console."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import queue
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
import zlib


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def command(action, **fields):
    return dict(command=str(uuid.uuid4()), action=action, **fields)


def submit(paused=False):
    return command("submit", experiment="neuron:variant:Fig5", paused=paused)


def until(test, seconds=45):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        value = test()
        if value:
            return value
        time.sleep(0.06)
    raise TimeoutError("Expected condition was not reached")


def replace_once(source, target):
    try:
        source.replace(target)
        return True
    except PermissionError:
        return False  # Windows reader still holds the previous version.


def stop(process):
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=8)


class Session:
    def __init__(self, base, portal, dispatcher, console, project):
        self.home = base / "workspace"
        self.home.mkdir()
        self.portal, self.dispatcher, self.console = portal, dispatcher, console
        self.project = base / "Fig5"
        self.project.mkdir()
        for name in ("project.ini", "README.md", "Interface.xml", "Model_00.xml", "Parameters_00.xml"):
            shutil.copyfile(project / name, self.project / name)
        (self.project / "stale.Output.txt").write_bytes(b"not an input\n")
        self.before = {p.name: sha(p) for p in self.project.iterdir()}
        self.web = self.manager = None
        self.http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self.env = dict(os.environ, HOME=str(base), USERPROFILE=str(base),
                        APPDATA=str(base / "app"), LOCALAPPDATA=str(base / "local"),
                        QT_QPA_PLATFORM="offscreen", NMSDK_LAB_HOME=str(base / "lab"),
                        NMSDK_PORTAL_INSTANCES=str(base / "instances"))
        for key in ("NMSDK_LAB_KEYS", "NMSDK_LAB_OUTPUT", "NMSDK_EDUCATION_PROBE",
                    "NMSDK_EDUCATION_TRACE", "DISPLAY", "WAYLAND_DISPLAY"):
            self.env.pop(key, None)
        self.manager_args = [dispatcher, "--workspace", self.home,
                             "--console", console, "--fig5", self.project]

    def run_dir(self, run_id):
        return self.home / "runs" / run_id

    def start(self, args):
        path = self.home.parent / (args[0].stem + ".log")
        with path.open("ab") as log:
            proc = subprocess.Popen(args, cwd=self.home.parent, text=True, env=self.env,
                                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=log)
        result = queue.Queue()
        threading.Thread(target=lambda: result.put(proc.stdout.readline()), daemon=True).start()
        try:
            line = result.get(timeout=15).strip()
            require(line and proc.poll() is None, f"startup failed: {path.read_bytes()[-200:]!r}")
            return proc, line
        except BaseException:
            stop(proc)
            raise

    def start_manager(self):
        self.manager, line = self.start(self.manager_args)
        require(line == "READY", "No dispatcher readiness acknowledgement")

    def start_web(self):
        self.web, self.url = self.start([self.portal, "--workspace", self.home, "--port", "0"])
        require(self.url.startswith("http://127.0.0.1:"), "Unexpected portal address")

    def api(self, message=None, *, status=200, suffix=""):
        headers = {"Origin": self.url.rstrip("/"), "X-NeuroModeler": "portal"}
        body = None
        if message is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(message).encode()
        req = urllib.request.Request(self.url + "api/runs" + suffix, data=body, headers=headers)
        try:
            response = self.http.open(req, timeout=8)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            data = json.load(response)
            require((response.code == status or (status is None and response.code in (200, 409)))
                    and data["ok"] == (response.code == 200),
                    f"API expected {status}, got {response.code}: {str(data)[:320]}")
            return data

    def find(self, run_id):
        row, = [r for r in self.api()["runs"] if r["id"] == run_id]
        return row

    def wait(self, run_id, state):
        def check():
            row = self.find(run_id)
            if row["state"] == state:
                return row
            require(row["state"] not in ("failed", "cancelled", "completed"),
                    f"Unexpected terminal status: {row}")
        return until(check)

    def verify(self, run_id):
        folder = self.run_dir(run_id)
        result = self.api(suffix=f"/{run_id}/result")
        require(result["id"] == run_id and result["matchesArchive"] is True, "Archive mismatch")
        fresh = result["data"]
        require(fresh["kind"] == "run" and fresh["version"] == 1 and fresh["hz"] == 8000, "Provenance")
        receipt = read(folder / "receipt.json")
        request = read(folder / "request.json")
        end = receipt.pop("result")
        require(receipt == request and end["runId"] == run_id and end["outcome"] == "completed",
                "Receipt or run identity mismatch")
        require(end["channels"] == [{"channelId": "1", "completedTicks": "3200"}], "Final counts")
        require(request["initial"]["engineSha256"] == sha(self.console), "Console digest")
        require(request["initial"]["snapshotSha256"] == sha(folder / "inputs.json"), "Snapshot digest")
        require({p.name: sha(p) for p in self.project.iterdir()} == self.before, "Source project modified")
        expected = dict(self.before)
        del expected["stale.Output.txt"]
        require({p.name: sha(p) for p in (folder / "snapshot").iterdir()} == expected, "Snapshot changed")
        logs = list(folder.glob("validation-*/validation.log"))
        require(len(logs) >= 1 and any(b"Configuration is VALID" in p.read_bytes() for p in logs),
                "No configuration validation")
        output = folder / "output"
        require(end["artifactSha256"] == sha(output / "manifest.json"), "Result manifest changed")
        manifest = read(output / "manifest.json")
        require(manifest["requestSha256"] == sha(folder / "request.json"), "Request binding")
        require(manifest["traceSha256"] == sha(output / "trace.bin"), "Wrong trace digest")
        raw = (self.portal.parent / "data/Fig5.dat").read_bytes()
        reference = zlib.decompress(raw[4:])
        require(hashlib.sha256(reference).hexdigest() ==
                "a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e", "Fig5 reference")
        actual = (output / "trace.bin").read_bytes()
        require(fresh["columns"] == read(self.portal.parent / "data/Fig5.json")["columns"]
                == manifest["columns"], "Unexpected columns")
        require(len(actual) == 3200*9*8 and len(fresh["samples"]) == 3200, "Truncated result")
        errors = [0.] * 9
        for i, (row, want) in enumerate(zip(struct.iter_unpack("<9d", actual),
                                            struct.iter_unpack("<9d", reference))):
            require(all(math.isfinite(x) for x in row) and list(row) == fresh["samples"][i],
                    f"JSON conversion changed row {i}")
            for j in range(9):
                diff = abs(row[j] - want[j])
                require(diff <= (0 if j in (3, 6, 8) else 1e-12), f"tick {i}, column {j}")
                errors[j] = max(diff, errors[j])
        peaks = [max(range(839, 1600), key=lambda i: fresh["samples"][i][col]) for col in (2, 5)]
        require(peaks == [913, 924], "Changed recovery maxima")
        return {"sha256": sha(output / "trace.bin"), "ticks": 3200, "max_abs_errors": errors,
                "peak_ticks": peaks, "engine_sha256": sha(self.console)}

    def close(self):
        # No new worker may start while the temporary workspace is being drained.
        stop(self.web)
        stop(self.manager)
        for directory in (self.home / "runs").glob("*"):
            path = directory / "control.json"
            if path.is_file() and not (directory / "receipt.json").exists():
                control = read(path)
                control.update(action="cancel", command=str(uuid.uuid4()))
                temp = path.with_suffix(".cleanup")
                temp.write_text(json.dumps(control), encoding="utf-8")
                until(lambda: replace_once(temp, path), 5)
        for directory in (self.home / "runs").glob("*"):
            if (directory / "worker.lock").exists():
                until(lambda: not (directory / "worker.lock").exists(), 12)


@contextmanager
def session(args):
    with tempfile.TemporaryDirectory(prefix="nm-dispatch-") as base:
        s = Session(Path(base).resolve(), args.portal.resolve(), args.dispatcher.resolve(),
                    args.console.resolve(), args.project.resolve())
        try:
            s.start_manager()
            s.start_web()
            yield s
        finally:
            s.close()


def cancel_at_finish(s):
    # Reproduce the on-disk boundary between durable command acceptance and
    # consumption of a finished worker's receipt. No arbitrary sleep or timing race.
    run_id = s.api(submit(True))["id"]
    s.wait(run_id, "paused")
    directory = s.run_dir(run_id)
    stop(s.manager)
    path = directory / "control.json"
    control = read(path)
    control.update(action="run", command=str(uuid.uuid4()))
    temp = path.with_suffix(".resume")
    temp.write_text(json.dumps(control), encoding="utf-8")
    until(lambda: replace_once(temp, path), 5)
    receipt = directory / "receipt.json"
    until(receipt.is_file)
    files = [receipt, directory/"output/trace.bin", directory/"output/manifest.json"]
    saved = [sha(f) for f in files]
    pending = command("cancel", id=run_id)
    index = s.home / "queue.json"
    queue_data = read(index)
    row, = [r for r in queue_data["runs"] if r["id"] == run_id]
    row.update(desired="cancel", command=pending["command"])
    queue_data["commands"][pending["command"]] = {"id": run_id, "request": pending}
    index.write_text(json.dumps(queue_data), encoding="utf-8")
    s.start_manager()
    require(s.api(pending)["id"] == run_id, "Cancellation was lost")
    require(s.find(run_id)["state"] == "completed" and saved == [sha(f) for f in files],
            "Pending cancellation replaced a committed result")
    return s.verify(run_id)


def exercise(s):
    report = {}
    require(not s.api()["runs"], "Initial queue not empty")
    conflict = subprocess.run(s.manager_args, cwd=s.home, capture_output=True, timeout=10, env=s.env)
    require(conflict.returncode != 0, "Second dispatcher obtained the same queue")
    request = submit(paused=True)
    first = s.api(request)["id"]
    require(s.api(request)["id"] == first, "A repeated command created another run")
    s.api(dict(request, paused=False), status=409)
    require(s.wait(first, "paused")["ticks"] == 0, "Start paused advanced simulation")
    marker = s.run_dir(first) / "started"
    identity = marker.read_bytes()
    second = s.api(submit())["id"]
    require(second != first and s.find(second)["state"] == "queued", "Queue order")
    source = s.run_dir(first) / "snapshot/README.md"
    missing = s.run_dir(first) / "held.md"
    until(lambda: replace_once(source, missing), 5)
    s.wait(first, "disconnected")
    stop(s.manager)
    s.start_manager()
    require(s.find(first)["state"] == "disconnected" and s.find(second)["state"] == "queued",
            "A lost snapshot released a live worker's slot")
    index = s.home / "queue.json"
    backup = s.home / "queue.saved"
    index.rename(backup)
    index.mkdir()  # Next status update cannot replace the queue atomically.
    missing.replace(source)
    until(lambda: s.api(status=None)["ok"] is False, 6)
    require(s.api(request)["id"] == first, "A committed request lost its ID during a write error")
    s.api(command("resume", id=first), status=409)
    require(read(s.run_dir(first) / "control.json")["action"] == "pause", "Unaudited resume")
    stop(s.manager)
    index.rmdir()
    backup.rename(index)
    s.start_manager()
    s.wait(first, "paused")
    require(marker.read_bytes() == identity and s.find(second)["state"] == "queued",
            "Worker identity lost on snapshot recovery")
    s.api(command("cancel", id=second))
    require(s.wait(second, "cancelled")["ticks"] == 0, "Pre-launch cancellation")
    require(not (s.run_dir(second) / "started").exists(), "Cancelled job was executed")
    require(read(s.run_dir(second) / "receipt.json")["result"]["outcome"] == "cancelled",
            "Queued cancellation lost")
    stop(s.web)
    s.start_web()
    require(s.find(first)["state"] == "paused", "Portal restart changed the run")
    stop(s.manager)
    s.api(status=503)
    s.start_manager()
    require(s.api(request)["id"] == first and len(s.api()["runs"]) == 2, "Replay after recovery")
    require(s.wait(first, "paused")["ticks"] == 0, "Recovery lost initial pause")
    require(marker.read_bytes() == identity, "Worker was replaced")
    duplicate = subprocess.run([s.console, "--portal-run", s.run_dir(first)],
                               env=s.env, cwd=s.home, capture_output=True, timeout=15)
    require(duplicate.returncode != 0 and not (s.run_dir(first)/"receipt.json").exists(),
            "Duplicate worker could claim a live run")
    resume = command("resume", id=first)
    s.api(resume)
    s.api(resume)
    require(s.wait(first, "completed")["ticks"] == 3200, "Premature completion")
    before = sha(s.run_dir(first) / "receipt.json")
    late = command("cancel", id=first)
    s.api(late)
    s.api(late)
    s.api(dict(submit(), command=late["command"]), status=409)
    require(s.find(first)["state"] == "completed" and sha(s.run_dir(first)/"receipt.json") == before,
            "Late cancellation replaced completed result")
    report["live"] = s.verify(first)
    cancelled = s.api(submit(True))["id"]
    s.wait(cancelled, "paused")
    s.api(command("cancel", id=cancelled))
    require(s.wait(cancelled, "cancelled")["ticks"] == 0, "Worker cancellation misreported")
    require((s.run_dir(cancelled) / "started").exists(), "Paused worker absent")
    report["checks"] = ["exclusive dispatcher", "duplicate submit", "conflict", "pause at zero",
                        "cancel queued", "reconnect portal", "restart dispatcher", "same worker",
                        "duplicate worker", "duplicate resume", "late cancel", "cancel paused"]
    # A failed publication and a changed result can never be presented as complete.
    faulty = s.api(submit(True))["id"]
    s.wait(faulty, "paused")
    (s.run_dir(faulty) / "output" / "manifest.json").mkdir()
    s.api(command("resume", id=faulty))
    require(s.wait(faulty, "failed")["diagnostic"], "No error for failed publication")
    s.api(suffix=f"/{faulty}/result", status=409)
    spontaneous = s.api(submit())["id"]
    s.wait(spontaneous, "completed")
    report["unpaused"] = s.verify(spontaneous)
    require(report["live"]["sha256"] == report["unpaused"]["sha256"], "Pause changed Fig5")
    trace = s.run_dir(spontaneous) / "output/trace.bin"
    trace.write_bytes(trace.read_bytes()[:-72])
    s.api(suffix=f"/{spontaneous}/result", status=409)
    require(s.find(spontaneous)["state"] == "failed", "Truncation was ignored")
    stop(s.manager)
    s.start_manager()
    require(s.find(first)["state"] == "completed" and len(s.api()["runs"]) == 5,
            "Terminal results lost during recovery")
    report["checks"] += ["manifest write failure", "full automatic execution",
                         "truncated result", "terminal recovery"]
    require(s.api(late)["id"] == first, "Late cancellation replay")
    s.api(dict(submit(), command=late["command"]), status=409)
    report["finish_race"] = cancel_at_finish(s)
    require(report["finish_race"]["sha256"] == report["live"]["sha256"], "Completion changed")
    report["checks"] += ["lost snapshot retains slot across restart", "same worker after recovery",
                         "no-op cancellation conflict after restart", "pending cancel at completion",
                         "queue write failure preserves accepted commands"]
    # The dispatcher must refuse corrupted delivery history before accepting commands.
    stop(s.manager)
    index = s.home / "queue.json"
    old = index.read_bytes()
    broken = json.loads(old)
    broken["commands"][late["command"]]["request"]["id"] = second
    index.write_text(json.dumps(broken), encoding="utf-8")
    conflict = subprocess.run(s.manager_args, cwd=s.home, capture_output=True, timeout=15, env=s.env)
    require(conflict.returncode != 0 and b"Invalid command history" in conflict.stderr,
            "Dispatcher reused a corrupted command history")
    index.write_bytes(old)
    s.start_manager()
    require(s.api(request)["id"] == first, "Restored history lost submission")
    report["checks"].append("damaged command history refused")
    report["status"] = "passed"
    return report


def arguments(browser=False):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "dispatcher", "console", "project"):
        parser.add_argument("--" + name, type=Path, required=True)
    if browser:
        parser.add_argument("--browser", choices=("chromium","firefox"), default="chromium")
        parser.add_argument("--out", type=Path)
    return parser.parse_args()


if __name__ == "__main__":
    with session(arguments()) as test:
        print(json.dumps(exercise(test), indent=2))
