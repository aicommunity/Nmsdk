"""Verify dispatcher-prepared Fig5 replay with the real console and no running dispatcher."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from worker_interactive import FILES, compact, control, events, exercise, same, sha
from worker_replay import approval, inventory, read, verify


def exercise_control(console, source, trace, number, case, entry):
    foreign = {"foreignReceipt": "receipt.json", "foreignBinding": "binding.json"}.get(case)
    spec = dict(approval(source, number), version=2)
    home = source.parent / spec["runId"]
    home.mkdir()
    (home / "output").mkdir()
    for sub in ("snapshot", "work"):
        shutil.copytree(source / "snapshot", home / sub)
    shutil.copyfile(source / "inputs.json", home / "inputs.json")
    request = read(source / "request.json")
    request["run"].update({key: spec[key] for key in ("runId", "instanceId", "replayOf", "initiatedBy")})
    (home / "request.json").write_bytes(compact(request))
    (home / "approval.json").write_bytes(compact(spec))
    identity = dict(version=1, runId=home.name, instanceId=spec["instanceId"], channelId="1")
    address = dict(identity, version=3, requestSha256=sha(compact(request)))
    invocation = [console, "--portal-replay-ready", home, sha(compact(spec))]
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_FORCE_STDERR_LOGGING="1", NMSDK_LLM_ENABLE="0")
    for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
        env[key] = str(home)
    options = dict(env=env, cwd=home, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def reject(args, code=64):
        response = subprocess.run(args, capture_output=True, timeout=30, **options)
        same("refusal code", code, response.returncode)
        for path in ("started", "progress.json", "receipt.json", "binding.json"):
            same("no " + path + " on refusal", False, (home / path).exists())

    if case == "interactive":
        reject(invocation)  # No control document.
        control(home, dict(address, schedule=[]), request, "pause", None)
        reject(invocation)  # A replay command may never contain a schedule.
        reject([console, "--portal-run", home])
        reject(invocation + ["--help"], 2)
    control(home, address, request, "pause", None)
    reject([*invocation[:-1], "0" * 64])
    expected = dict(identity, ticks=0, seconds=0, state="paused")
    plan = []
    if "schedule" in spec:
        plan = [dict(row, actor="replay") for row in events(home.name)[0]]
        expected.update(scheduled=4, applied=0, scheduleSha256=sha(compact(plan)),
                        journalSha256=address["requestSha256"])
    log = home / "worker.log"
    with log.open("wb") as stream, subprocess.Popen(invocation, stdout=stream, stderr=subprocess.STDOUT,
                                                    **options) as process:
        try:
            path = home / "progress.json"
            deadline = time.monotonic() + 40
            while not path.exists():
                if process.poll() is not None or time.monotonic() > deadline:
                    raise ValueError(f"{case}: no initial pause, exit {process.returncode}")
                time.sleep(.025)
            same("paused at zero", expected, read(path))
            same("console PID", str(process.pid), (home / "started").read_text().strip())
            entry["paused"] = expected
            if case == "interactive":
                duplicate = subprocess.run(invocation, capture_output=True, timeout=30, **options)
                same("exclusive worker", 64, duplicate.returncode)
                same("unchanged pause", expected, read(path))
            if foreign:
                # The dispatcher may be unable to deliver even a cancellation.
                # Leave the pause intact. The worker must terminate on its own.
                paused_control = (home / "control.json").read_bytes()
                marker = ((source / "receipt.json").read_bytes() if foreign == "receipt.json" else
                          compact(dict(version=1, runId=source.name, approvalSha256=sha(compact(spec)),
                                       receiptSha256=spec["receiptSha256"])))
                with (home / foreign).open("xb") as file:
                    file.write(marker)
                entry["exitCode"] = process.wait(timeout=15)
            else:
                # A syntactically valid control with one extra key must also
                # fail after startup. Do not lose or execute any original event.
                command = dict(address, schedule=[]) if case == "injected" else address
                control(home, command, request, "cancel" if case == "cancel" else "run", None)
                entry["exitCode"] = process.wait(timeout=90)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
    same("terminal code", 65 if foreign else 66 if case == "injected" else 0, entry["exitCode"])
    if foreign:
        same("released worker lock", False, (home / "worker.lock").exists())
        same("still paused at zero", expected, read(path))
        same("no new command", paused_control, (home / "control.json").read_bytes())
        same("no generated output", [], list((home / "output").iterdir()))
        same("preserved foreign marker", {foreign: marker},
             {name: (home / name).read_bytes() for name in ("receipt.json", "binding.json") if (home / name).exists()})
        entry.update(outcome="refused", preserved=foreign)
    elif case in ("cancel", "injected"):
        receipt = read(home / "receipt.json")
        result = receipt.pop("result")
        same("unexecuted journal", request, receipt)
        same("outcome", "failed" if case == "injected" else "cancelled", result["outcome"])
        same("no ticks", [dict(channelId="1", completedTicks="0")], result["channels"])
        same("empty trace", b"", (home / "output/trace.bin").read_bytes())
        same("retained plan", compact(plan), (home / "output/schedule.json").read_bytes())
        manifest = read(home / "output/manifest.json")
        same("no match", False, manifest["matches"])
        same("manifest", result["artifactSha256"], sha(compact(manifest)))
        same("binding", sha((home / "receipt.json").read_bytes()), read(home / "binding.json")["receiptSha256"])
        if case == "injected":
            same("reason", "Missing or invalid queued replay control", result["diagnostic"])
        entry["outcome"] = result["outcome"]
    else:
        verify(source, home, spec, trace, log.read_bytes().decode(errors="replace"), entry)
    before = inventory(home)
    same("no repeated execution", 64, subprocess.run(invocation, capture_output=True, timeout=30, **options).returncode)
    same("unchanged terminal files", before, inventory(home))
    entry["ok"] = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--console", required=True, type=Path)
    parser.add_argument("--project", required=True, type=Path)
    args = parser.parse_args()
    console = args.console.resolve(strict=True)
    files = {name: (args.project / name).read_bytes() for name in FILES}
    report = dict(ok=False, engineSha256=sha(console.read_bytes()), cases={})
    try:
        with tempfile.TemporaryDirectory(prefix="nm-control-") as tmp:
            for number, mode in enumerate(("fixed", "interactive"), 5):
                source = Path(tmp).resolve() / str(number)
                trace = exercise(console, source, files, report["engineSha256"], mode, {})
                original = inventory(source)
                cases = (mode, "foreignReceipt") if mode == "fixed" else (mode, "cancel", "injected", "foreignBinding")
                for i, case in enumerate(cases, number * 10):
                    entry = report["cases"][case] = dict(ok=False)
                    exercise_control(console, source, trace, i, case, entry)
                    same("immutable original", original, inventory(source))
        report["ok"] = True
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, IndexError, subprocess.TimeoutExpired) as exc:
        report["firstDifference"] = str(exc)
    print(compact(report).decode())
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
