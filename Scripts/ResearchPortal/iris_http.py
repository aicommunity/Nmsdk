"""Exercise the real local Iris2022 controller. Use --full for a complete independent series."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

from dispatch_integration import Session, command, read, require, sha, stop, until
from iris_protocol import PROFILE, FILES, ARCHIVE


class IrisSession(Session):
    """Own only the private jobs submitted by this test, even after a lost response."""
    def __init__(self, *args):
        super().__init__(*args)
        self.submitted = set()

    def close(self):
        super().close()
        for key in self.submitted:
            folder = self.home / "iris2022" / key
            if not (folder / "request.json").is_file():
                continue
            request = read(folder / "request.json")["command"]
            require(request["command"] == key and request["action"] == "irisStart", "Unknown job owner")
            if not (folder / "receipt.json").exists() and not (folder / "cancel.json").exists():
                temp = folder / "test-stop.json"
                temp.write_text(json.dumps(command("irisCancel", id=key, queue=request["queue"])), encoding="utf-8")
                temp.replace(folder / "cancel.json")
            until(lambda: (folder / "receipt.json").exists() and not (folder / "supervisor.lock").exists(), 20)


def api(s, message=None, expected=200):
    headers = {"Origin": s.url.rstrip("/"), "X-NeuroModeler": "portal"}
    content = None
    if message is not None:
        content = json.dumps(message).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(s.url+"api/iris2022", data=content, headers=headers)
    try:
        response = s.http.open(req, timeout=30)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        payload = response.read()
        require(response.code == expected, f"Expected {expected}, received {response.code}: {payload[:220]!r}")
        if expected == 400:
            return
        obj = json.loads(payload)
        require(obj["ok"] == (expected == 200), "Invalid response")
        return obj


def launch(s, msg):
    s.submitted.add(msg["command"])
    reply = api(s, msg)
    require(reply == dict(ok=True, queue=msg["queue"], id=msg["command"]), "Wrong acceptance")
    require(reply == api(s, msg), "Duplicate was not acknowledged")
    return reply["id"]


def wait(s, key, states):
    def poll():
        row = api(s)["run"]
        require(row["id"] == key and row["state"] not in ("failed", "interrupted"), f"Unexpected state {row}")
        return row if row["state"] in states else None
    return until(poll, 45)


def check_run(s, args):
    profile = s.home.parent / "source"
    profile.mkdir()
    for name in FILES:
        shutil.copyfile(args.profile / name, profile / name)
    before = {name: sha(profile / name) for name in FILES}
    for workspace in (profile, profile / "missing" / "workspace", profile.parent):
        args_bad = s.manager_args.copy()
        args_bad[2] = workspace
        check = subprocess.run([*args_bad, "--iris2022", profile], cwd=s.home.parent, env=s.env,
                               capture_output=True, timeout=10)
        require(check.returncode == 1 and b"Workspace must be separate" in check.stderr, "Overlapping workspace")
        require(set(p.name for p in profile.iterdir()) == set(FILES), "Dispatcher wrote to the source")
    s.start_manager()
    s.start_web()
    initial = api(s)
    require(not initial["enabled"] and initial["run"] is None, "Must opt in to reconstruction")
    queue = initial["queue"]
    req = command("irisStart", queue=queue, after="")
    require(api(s, req, 409)["error"] == "iris_disabled", "Unexpected implicit enablement")
    stop(s.manager)
    s.manager_args.extend(["--iris2022", profile])
    s.start_manager()
    require(api(s)["queue"] == queue and api(s)["enabled"], "Invalid queue binding")
    api(s, dict(req, folder="unknown"), 400)
    api(s, dict(req, after=1), 400)
    require(api(s, dict(req, queue="a"*64), 409)["error"] == "iris_changed", "Queue change not detected")
    for filename in ("Model_00.xml", "Parameters_00.xml"):
        file = profile / filename
        source = file.read_bytes()
        modified = source.replace(b">2</HistoricalCompatibility>", b">1</HistoricalCompatibility>")
        require(modified != source, "No mode found")
        file.write_bytes(modified)
        require(api(s, req, 409)["error"] == "iris_source" and api(s)["run"] is None, "Wrong mode accepted")
        file.write_bytes(source)

    key = launch(s, req)
    row = wait(s, key, {"running"})
    folder = s.home / "iris2022" / key
    require(row["engineSha256"] == sha(s.console) and
            {n: sha(folder / "Iris2022" / n) for n in FILES} == before, "Wrong snapshot or console")
    require(api(s, command("irisStart", queue=queue, after=key), 409)["error"] == "iris_busy", "Overlap")
    api(s, dict(action="irisCancel", command=key, queue=queue, id=key), 400)
    until(lambda: (folder / "console.lock").exists() and (folder / "EventsLog").is_dir(), 20)
    stop(s.manager)
    s.start_manager()
    require(api(s, req)["id"] == key and api(s)["run"]["id"] == key, "Lost control after restart")
    cancel = command("irisCancel", queue=queue, id=key)
    require(api(s, cancel) == api(s, cancel), "Duplicate cancellation changed")
    cancelled = wait(s, key, {"cancelled"})
    require(cancelled["receiptSha256"] is None and not cancelled["stages"], "Cancelled run credited")
    until(lambda: not (folder / "supervisor.lock").exists(), 10)
    anchor = folder.parent / "latest.json"
    backup = anchor.with_suffix(".missing")
    anchor.replace(backup)
    try:
        require(api(s, None, 409)["error"] == "iris_storage", "Missing anchor treated as empty history")
        require(api(s, req, 409)["error"] == "iris_storage", "Lost history allowed new job")
    finally:
        backup.replace(anchor)
    require(api(s)["run"] == cancelled, "Cannot recover the anchor")
    report = dict(status="passed", queue=queue, cancelled=cancelled, source=before, engine=sha(s.console),
                  dispatcher=sha(s.dispatcher), portal=sha(s.portal))
    if args.full:
        msg = command("irisStart", queue=queue, after=key)
        primary = launch(s, msg)
        require(api(s, req, 409)["error"] == "iris_changed", "Stale resubmission")
        run = wait(s, primary, {"running"})
        print("Independent run", primary, flush=True)
        started = time.monotonic()
        last = (-1, -1)
        while run["state"] == "running":
            if time.monotonic()-started > 21600:
                api(s, command("irisCancel", queue=queue, id=primary))
                raise TimeoutError("Iris2022 did not complete")
            current = (len(run["stages"]), run["partial"])
            if current != last:
                require(current >= last, f"Progress regressed from {last} to {current}")
                last = current
                if current[1] == 0:
                    print("Complete stages", current[0], flush=True)
            time.sleep(2)
            run = api(s)["run"]
        require(run["state"] == "completed" and run["id"] == primary, f"Unexpected final state {run}")
        folder = s.home / "iris2022" / primary
        require(run["receiptSha256"] == sha(folder/"receipt.json"), "Receipt changed")
        require(run["stages"] == read(ARCHIVE)["authorRecords"], "Reconstruction differs from the archive")
        stop(s.manager)
        s.start_manager()
        require(api(s)["run"] == run and api(s, msg)["id"] == primary, "Completion lost across restart")
        require(api(s, command("irisCancel", queue=queue, id=primary), 409)["error"] == "iris_finished",
                "Stopped completed calculation")
        report.update(run=run, elapsed=time.monotonic()-started)
    require(before == {n: sha(profile/n) for n in FILES}, "Source changed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "dispatcher", "console", "project"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=PROFILE)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    require(not args.full or args.out, "Use --out to retain the complete experiment")
    with tempfile.TemporaryDirectory(prefix="nm-iris-") as tmp:
        base = Path(tmp).resolve()
        if args.out:
            base = args.out.resolve()
            require(all(p.resolve() not in base.parents for p in (args.profile, args.project)), "Select a separate folder")
            base.mkdir(parents=True, exist_ok=False)
        s = IrisSession(base, args.portal.resolve(), args.dispatcher.resolve(), args.console.resolve(), args.project.resolve())
        try:
            report = check_run(s, args)
        finally:
            s.close()
        (base/"iris-http.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
        print("Iris2022 checks passed")


if __name__ == "__main__":
    main()
