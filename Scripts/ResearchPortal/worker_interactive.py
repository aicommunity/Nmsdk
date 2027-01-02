"""Drive the actual Fig5 console with isolated jobs, without a dispatcher."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import time
import uuid


FILES = ("Interface.xml", "Model_00.xml", "Parameters_00.xml", "README.md", "project.ini")
COLUMNS = ["t0", "t1", "CSNM.Output[0]", "CSNM.Output[1]", "CSNM.Output[2]",
           "IaF.Output[0]", "IaF.Output[1]", "IaF.Output[2]", "PGenerator.Output"]
ROW = struct.Struct("<9d")
TARGET = dict(object="PGenerator", parameter="Amplitude", unit="1")
# id, actor, boundary, order, previous, accepted. Order at tick 800 opposes ID order.
EVENTS = (("94", "window", 800, 0, 1, .25), ("91", "browser", 800, 1, .25, .75),
          ("92", "window", 801, 0, .75, .5), ("93", "browser", 802, 0, .5, .5))


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def same(where, expected, actual):
    """Report the first differing field, including array index and type."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        same(where + ".keys", sorted(expected), sorted(actual))
        for key in expected:
            same(f"{where}.{key}", expected[key], actual[key])
    elif isinstance(expected, list) and isinstance(actual, list):
        same(where + ".length", len(expected), len(actual))
        for i, (a, b) in enumerate(zip(expected, actual)):
            same(f"{where}[{i}]", a, b)
    elif expected != actual or type(expected) != type(actual):
        raise ValueError(f"{where}: expected {expected!r}, got {actual!r}")


def prepare(folder, files, engine, interactive):
    folder.mkdir()
    (folder / "output").mkdir()
    for sub in ("snapshot", "work"):
        (folder / sub).mkdir()
        for name, data in files.items():
            (folder / sub / name).write_bytes(data)
    inputs = compact(dict(version=1, files=[dict(path=name, bytes=len(data), sha256=sha(data))
                                            for name, data in files.items()]))
    (folder / "inputs.json").write_bytes(inputs)
    initial = dict(experiment="neuron:variant:Fig5", engineSha256=engine, snapshotSha256=sha(inputs))
    if not interactive:
        initial["publication"] = "neuron:publication:2022"
    run = dict(runId=folder.name, ownerId="2", machineId="3", instanceId="4", projectId="5",
               revision="1", execution="background", initiatedBy="browser",
               mode="interactive" if interactive else "fixed")
    channel = dict(channelId="1", frequencyHz=8000, targetTicks="3200",
                   controls=[TARGET] if interactive else [])
    request = dict(format="NeuroModeler.Experiment/1", run=run, initial=initial,
                   channels=[channel], changeCount="0", changes=[])
    (folder / "request.json").write_bytes(compact(request))
    return request


def events(run_id):
    schedule, changes = [], []
    for cmd, actor, tick, order, previous, value in EVENTS:
        common = dict(commandId=cmd, runId=run_id, channelId="1", actor=actor, target=TARGET)
        schedule.append(dict(common, tick=str(tick), value=value))
        changes.append(dict(common, completedTicks=str(tick), order=str(order), previous=previous,
                            accepted=value, modelTimeSeconds=tick / 8000))
    return schedule, changes


def control(folder, identity, request, action, schedule):
    message = dict(identity, action=action, command=str(uuid.uuid4()))
    if schedule is not None:
        message.update(version=2, requestSha256=sha(compact(request)), schedule=schedule)
    pending = folder / "next-control.json"
    pending.write_bytes(compact(message))
    # A Windows reader may still be holding the previous version open.
    for attempt in range(10):
        try:
            pending.replace(folder / "control.json")
            return
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(.01 * (attempt + 1))


def paused(process, folder, identity, request, schedule):
    deadline = time.monotonic() + 30
    status = {}
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"worker stopped before pause (code {process.returncode})")
        try:
            status = json.loads((folder / "progress.json").read_bytes())
        except (FileNotFoundError, PermissionError):
            time.sleep(.025)
            continue
        for key, value in dict(identity, ticks=0, state="paused", applied=0,
                               journalSha256=sha(compact(request))).items():
            same("progress." + key, value, status.get(key))
        if schedule and status.get("scheduled") == 0:
            time.sleep(.025)
            continue
        same("progress.scheduled", len(schedule), status.get("scheduled"))
        same("progress.scheduleSha256", sha(compact(schedule)), status.get("scheduleSha256"))
        same("progress.seconds", 0, status.get("seconds"))
        return status
    raise TimeoutError(f"no pause with {len(schedule)} scheduled commands, last progress {status}")


def inspect_trace(trace, ticks, interactive):
    same("trace.bytes", ticks * ROW.size, len(trace))
    signal = []
    for i, row in enumerate(ROW.iter_unpack(trace)):
        for column, value in enumerate(row):
            if not math.isfinite(value):
                raise ValueError(f"tick {i} {COLUMNS[column]}: {value}")
            if column < 2 and abs(value - (i + column) / 8000) > 1e-12:
                raise ValueError(f"tick {i} {COLUMNS[column]}: expected {(i + column) / 8000}, got {value}")
        # The generator samples Amplitude on each rising edge, not during the pulse.
        amplitude = 0.
        if 800 <= i < 808:
            amplitude = .75 if interactive else 1.
        elif 2400 <= i < 2408:
            amplitude = .5 if interactive else 1.
        same(f"tick {i} {COLUMNS[8]}", amplitude, row[8])
        signal.append({0.: "0", .75: "A", .5: "B", 1.: "1"}[row[8]])
    return sha("".join(signal).encode())


def verify(folder, identity, request, outcome, schedule, changes, report):
    receipt = json.loads((folder / "receipt.json").read_bytes())
    result = receipt.pop("result")
    journal = dict(request, changes=changes, changeCount=str(len(changes)))
    same("journal", journal, receipt)
    ticks = 3200 if outcome == "completed" else 0
    report.update(outcome=result["outcome"], ticks=result["channels"][0]["completedTicks"],
                  changes=receipt["changes"])
    expected = dict(runId=folder.name, outcome=outcome,
                    channels=[dict(channelId=identity["channelId"], completedTicks=str(ticks))])
    if outcome == "failed":
        diagnostic = result.get("diagnostic", "")
        if not isinstance(diagnostic, str) or not diagnostic.strip():
            raise ValueError("missing failure diagnostic")
        expected["diagnostic"] = report["diagnostic"] = diagnostic
    output = folder / "output"
    trace = (output / "trace.bin").read_bytes()
    report["signalSha256"] = inspect_trace(trace, ticks, schedule is not None)
    manifest = dict(identity, requestSha256=sha(compact(request)), encoding="binary64-le",
                    columns=COLUMNS, timeUnit="s", potentialUnit="1", frequencyHz=8000,
                    ticks=ticks, bytes=len(trace), traceSha256=sha(trace))
    if schedule is not None:
        schedule_bytes = (output / "schedule.json").read_bytes()
        same("schedule", schedule, json.loads(schedule_bytes))
        same("schedule.bytes", sha(compact(schedule)), sha(schedule_bytes))
        manifest.update(version=2, journalSha256=sha(compact(journal)), scheduleSha256=sha(schedule_bytes))
        manifest.update(outcome=outcome, diagnosticSha256=sha(expected.get("diagnostic", "").encode()))
    data = (output / "manifest.json").read_bytes()
    same("manifest", manifest, json.loads(data))
    same("manifest.bytes", sha(compact(manifest)), sha(data))
    expected["artifactSha256"] = sha(data)
    same("result", expected, result)
    same("request.bytes", sha(compact(request)), sha((folder / "request.json").read_bytes()))
    same("inputs.bytes", request["initial"]["snapshotSha256"], sha((folder / "inputs.json").read_bytes()))
    report.update(traceSha256=sha(trace), artifactSha256=sha(data), scheduled=len(schedule or []))
    return trace


def exercise(worker, folder, files, engine, name, report):
    interactive = name != "fixed"
    request = prepare(folder, files, engine, interactive)
    identity = dict(version=1, runId=folder.name, instanceId="4", channelId="1")
    commands, changes = events(folder.name)
    if name == "early":
        control(folder, identity, request, "run", commands)
    else:
        control(folder, identity, request, "pause" if interactive else "run", [] if interactive else None)
    outcome = "completed" if name in {"fixed", "interactive", "resume"} else (
        "cancelled" if name == "cancel" else "failed")
    accepted = commands if name in {"interactive", "cancel", "resume", "changed", "shrink"} else []
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_FORCE_STDERR_LOGGING="1", NMSDK_LLM_ENABLE="0")
    for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
        env[key] = str(folder)
    log = folder / "worker.log"
    with log.open("wb") as stream, subprocess.Popen(
            [worker, "--portal-run", folder], env=env, cwd=folder, stdin=subprocess.DEVNULL,
            stdout=stream, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as process:
        try:
            if interactive and name != "early":
                report["initialPause"] = paused(process, folder, identity, request, [])
                if accepted and name != "resume":
                    control(folder, identity, request, "pause", commands)
                    report["scheduledPause"] = paused(process, folder, identity, request, commands)
                if name == "duplicate":
                    commands.append(commands[0])
                elif name == "foreign":
                    commands[-1]["target"] = dict(TARGET, parameter="Delay")
                elif name == "changed":
                    commands = [dict(commands[0], value=.375), *commands[1:]]
                elif name == "shrink":
                    commands = commands[:-1]
                control(folder, identity, request, "cancel" if name in {"cancel", "cancelAppend"} else "run", commands)
            report["exitCode"] = process.wait(timeout=90)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            report["exitCode"] = process.returncode
    same("exitCode", 66 if outcome == "failed" else 0, report["exitCode"])
    same("started", str(process.pid), (folder / "started").read_text().strip())
    for filename, data in files.items():
        same("snapshot." + filename, sha(data), sha((folder / "snapshot" / filename).read_bytes()))
    return verify(folder, identity, request, outcome, accepted if interactive else None,
                  changes if interactive and outcome == "completed" else [], report)


def difference(a, b):
    for tick, (left, right) in enumerate(zip(ROW.iter_unpack(a), ROW.iter_unpack(b))):
        for column, (x, y) in enumerate(zip(left, right)):
            if x != y:
                return dict(tick=tick, column=COLUMNS[column], reference=x, actual=y)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", type=Path, required=True)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--fixed", type=Path, help="optionally compare with a completed fixed job (read only)")
    args = parser.parse_args()
    worker = args.worker.resolve(strict=True)
    files = {name: (args.project / name).read_bytes() for name in FILES}
    engine = sha(worker.read_bytes())
    report = dict(ok=True, engineSha256=engine, cases={}, firstDifference=None)
    traces = {}
    with tempfile.TemporaryDirectory(prefix="nm-journal-") as tmp:
        cases = ("fixed", "interactive", "cancel", "duplicate", "foreign", "resume", "changed", "shrink",
                 "early", "cancelAppend")
        for number, name in enumerate(cases, 5):
            entry = report["cases"][name] = dict(ok=False)
            folder = Path(tmp).resolve() / str(number)
            try:
                traces[name] = exercise(worker, folder, files, engine, name, entry)
                if name in {"early", "cancelAppend"}:
                    reason = ("New Fig5 commands require a confirmed pause" if name == "early"
                              else "Cannot add Fig5 commands while cancelling")
                    same(name + " diagnostic", reason, entry.get("diagnostic"))
                if name == "resume" and "interactive" in traces:
                    same("schedule delivered with resume", None, difference(traces["interactive"], traces[name]))
                    same("identical traces", sha(traces["interactive"]), sha(traces[name]))
                if name == "fixed":
                    # The verified 3,200 by nine binary64 trace from stage 06 (IntegrationChecks.json).
                    same("baseline trace", "11c241ac9a77db662b52a97567887f9e600edad032de2a85b508b11292f5f17e",
                         entry["traceSha256"])
                if name == "fixed" and args.fixed:
                    reference = (args.fixed / "output/trace.bin").read_bytes()
                    inspect_trace(reference, 3200, False)
                    same("existing fixed job", None, difference(reference, traces[name]))
                entry["ok"] = True
            except (OSError, ValueError, RuntimeError, TypeError, KeyError, IndexError, subprocess.TimeoutExpired) as exc:
                report["ok"] = False
                entry["error"] = str(exc)
                log = folder / "worker.log"
                if log.exists():
                    entry["workerLog"] = log.read_bytes()[-1200:].decode(errors="replace")
                if report["firstDifference"] is None:
                    report["firstDifference"] = dict(case=name, error=str(exc))
    if "fixed" in traces and "interactive" in traces:
        report["firstChangeFromFixed"] = difference(traces["fixed"], traces["interactive"])
        change = report["firstChangeFromFixed"]
        if not change or change["tick"] != 800:
            report["ok"] = False
            if report["firstDifference"] is None:
                report["firstDifference"] = dict(case="interactive", error="expected first change at tick 800")
    print(compact(report).decode())
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
