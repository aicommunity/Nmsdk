"""Observe a real Neuron Lab console alongside a Designer and a separate Fig5 queue worker."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import urllib.request
import zlib

from designer_integration import Designer, valid_uuid, verify_state
from designer_steps import verify
from desktop_integration import DesktopTemp, environment, fig5, launch, private_runtime, uint64
from dispatch_integration import Session, command, read, require, sha, stop, submit, until


def start_lab(stack, args, instances, files, known, *, mode="portal", language="en"):
    home = instances.parent / "lab"
    env = environment(home, instances)
    env["NMSDK_TRAINING_LANGUAGE"] = language
    steps = home / "lab" / "portal"
    steps.mkdir(parents=True, mode=0o700)
    (steps / "fixture.flag").touch(exist_ok=False)
    # Keep the catalogue's relative project path. A --config user project
    # deliberately has no public catalogue label.
    assets = home / "Configs" / "NeuronLab"
    (assets / "References").mkdir(parents=True)
    source = next(p for p in args.project.parents if p.name == "Configs") / "NeuronLab"
    for name in ("catalog.json", "References/Fig5.json", "References/Fig5.dat"):
        shutil.copyfile(source / name, assets / name)
    project = assets.parent / "SpikeSamples/NM-Neurons/Article2022/Fig5"
    project.mkdir(parents=True)
    for name, data in files.items():
        (project / name).write_bytes(data)
    runtime = private_runtime(args.gui, home).parent
    driver = runtime / args.driver.name
    require(driver.name.startswith("NeuronLabProbe") and
            args.console.name == ("NeuroModelerConsole.exe" if os.name == "nt" else "NeuroModelerConsole"),
            "Expected the Qt laboratory driver and the regular NeuroModelerConsole")
    shutil.copy(args.driver, driver)
    shutil.copy(args.console, runtime / args.console.name)
    shutil.copyfile(runtime / "NeuroModeler.ini", runtime / "NeuroModelerConsole.ini")
    binary = driver.read_bytes()
    require(b"NMSDK_PORTAL_TEST_HOME" in binary and b"LAB_MODE" in binary and b"00-ready" in binary,
            "Missing offscreen laboratory fixture")
    if os.name == "nt":
        env["QT_QPA_FONTDIR"] = str(Path(os.environ["SystemRoot"]) / "Fonts")
    env.update(NMSDK_PORTAL_TEST_HOME=str(home), NMSDK_LAB_TEST="1", NMSDK_LAB_ASSETS=str(assets),
               NMSDK_PORTAL_APPLICATION_RUNS=str(home / "ApplicationRuns"),
               NMSDK_PORTAL_COPIES=str(home / "Copies"), LAB_MODE=mode, LAB_WIDTH="1366",
               LAB_HEIGHT="768", LAB_JOB="01", LAYOUT_FIXED_SCALE="1", QT_SCALE_FACTOR="1")
    with (home / "gui.log").open("xb") as log:
        proc = subprocess.Popen([driver, "--scenario", "neuron-lab"], env=env, cwd=runtime,
                                stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    stack.callback(stop, proc)
    checkpoint(steps, proc, "00-ready")
    keys = {path.stem for path in instances.glob("*.lock")} - known.keys()
    require(len(keys) == 1 and uint64(next(iter(keys))) and (home / "ui-test.ini").is_file(),
            "Expected one privately registered laboratory")
    key, = keys
    known[key] = (proc, "neuron-lab")
    return key, steps, project


def checkpoint(steps, proc, name, signal=None):
    ack = steps / (name + ".json")
    if signal:
        require(not ack.exists(), f"Qt advanced before {signal}")
        (steps / signal).touch(exist_ok=False)

    def available():
        require(proc.poll() is None, f"Laboratory exited at {name} with code {proc.returncode}")
        return ack.is_file()
    try:
        until(available, 50)
    except (TimeoutError, ValueError) as error:
        log = steps.parent / "tests.log"
        detail = log.read_text(encoding="utf-8", errors="replace").splitlines()[-4:] if log.exists() else []
        raise RuntimeError(f"No laboratory checkpoint {name}: {detail}") from error
    return read(ack)


def rows(session):
    request = urllib.request.Request(session.url + "api/instances", headers={"X-NeuroModeler": "portal"})
    with session.http.open(request, timeout=8) as response:
        require(response.code == 200 and response.headers.get_content_type() == "application/json",
                "Unexpected desktop response")
        data = json.load(response)
    require(set(data) == {"ok", "instances"} and data["ok"] is True and isinstance(data["instances"], list),
            "Unexpected instance list")
    result = {row["id"]: row for row in data["instances"]}
    require(len(result) == len(data["instances"]), "Duplicate instance IDs")
    return result


def row_for(key, process, active, windows, lab=None):
    entries = [dict(scenario=name, visible=name == active, minimized=False) for name in windows]
    project = dict(open=False, label="", channels=0) if lab else dict(open=True, label="Fig5", channels=1)
    row = dict(id=key, pid=str(process.pid), connection="online", active=active, switching=False,
               windows=entries, project=project)
    if lab:
        row["lab"] = lab
    return row


def confirmed(session, expected, known):
    last = {}

    def matching():
        require(all(p.poll() is None for p, _ in known.values()), "A GUI exited unexpectedly")
        current = rows(session)
        require(current.keys() <= expected.keys(), "A worker appeared as a separate desktop")
        last.update(current)
        # Discovery can still be reporting the previous stable phase.
        if current.keys() != expected.keys():
            return None
        for key, row in current.items():
            if dict(row, windows=sorted(row["windows"], key=lambda w: w["scenario"])) != expected[key]:
                return None
        return current
    try:
        return until(matching, 15)
    except TimeoutError as error:
        raise ValueError(f"Portal and Qt disagree: expected {expected}, received {last}") from error


def trace(folder, ticks, archive, columns):
    meta = read(folder / "trace.json")
    doc = read(folder / "experiment.json")
    require(doc["format"] == "NeuronLab/1" and doc["name"] == "Fig5" and doc["duration"] == 400
            and doc["hz"] == meta["hz"] == 8000 and doc["state"] == ("Complete" if ticks == 3200 else "Stopped"),
            "Wrong archived experiment or completion reason")
    names = meta["columns"]
    require(len(set(names)) == len(names) and set(columns) <= set(names), "Missing or ambiguous Fig5 signals")
    indices = [names.index(name) for name in columns]
    raw = (folder / "trace.bin").read_bytes()
    require(len(raw) == ticks * len(names) * 8 and (folder / "reference.bin").read_bytes() == archive,
            "Wrong laboratory recording size or reference")
    values = b"".join(struct.pack("<9d", *(row[i] for i in indices))
                      for row in struct.iter_unpack(f"<{len(names)}d", raw))
    return values, dict(ticks=ticks, width=len(names), sha256=sha(folder / "trace.bin"),
                        selected_sha256=hashlib.sha256(values).hexdigest(),
                        experiment_sha256=sha(folder / "experiment.json"))


def export(folder, target, private):
    # Do not export Qt preferences, console logs, caches or arbitrary attachments.
    files = ["trace.bin", "trace.json", "reference.bin", "reference.json", "experiment.json", "assembled.xml"]
    files += [root + "/" + name for root in ("model", "base") for name in
              ("project.ini", "README.md", "Interface.xml", "Model_00.xml", "Parameters_00.xml")]
    for name in files:
        src, dst = folder / name, target / name
        require(src.resolve() == src and src.is_file(), f"Invalid archive entry {name}")
        if src.suffix != ".bin":
            data = src.read_bytes().replace(b"\\", b"/").replace(b"//", b"/").lower()
            require(private.as_posix().encode().lower() not in data, f"Private path in {name}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        require(sha(src) == sha(dst), f"Changed laboratory archive {name}")


def exercise(args, base, stack, files):
    instances = base / "instances"
    for directory in (instances, base / "ipc"):
        directory.mkdir(mode=0o700)
    session = Session(base, args.portal, args.dispatcher, args.console, args.project)
    session.env = environment(base, instances)
    known = {}
    designer = launch(stack, args.gui, instances, files, known)
    lab, steps, project = start_lab(stack, args, instances, files, known)
    worker = known[lab][0]
    stack.callback(session.close)
    session.start_manager()
    session.start_web()
    api = Designer(session, known)
    browser = None
    if args.browser:
        from lab_browser import LabBrowser
        browser = LabBrowser(stack, args, session)
    elif args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    neighbour = row_for(designer, known[designer][0], "designer", ["designer"])
    stages, records = {}, {}
    ready = read(steps / "00-ready.json")
    opening = ready["lab"]["project"]
    require(valid_uuid(opening), "Invalid laboratory project identity")
    origin = dict(view="project", project=opening, label="Fig5", run=None)
    original = None

    def point(name, signal=None, *, phase=None, run_id=None, hidden=False, observe=False):
        nonlocal original
        qt = checkpoint(steps, worker, name, signal)
        expected = dict(origin)
        ticks = 3200 if phase == "completed" else 1 if phase else 0
        require(qt["parent"] == str(worker.pid) and qt["visible"] is not hidden and qt["ticks"] == ticks,
                f"Wrong native parent, visibility or count at {name}")
        if phase:
            row = qt["lab"]["run"]
            token = row["id"]
            require(valid_uuid(token) and (run_id is None or token == run_id), f"Run changed at {name}")
            child = qt["child"]
            require((uint64(child) and child not in (str(worker.pid), neighbour["pid"])) if phase == "paused"
                    else child == "", f"Wrong native child PID at {name}")
            expected["run"] = dict(id=token, pid=child, phase=phase, ticks=ticks, hz=8000, point=0, points=0)
            require(re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9]{3}-[0-9a-f]{5}", qt["directory"]),
                    "Unsafe laboratory recording name")
        require(qt["lab"] == expected, f"Incorrect laboratory snapshot at {name}: {qt['lab']}")
        records[name] = qt
        if name == "03-offline":
            return
        windows = ["neuron-lab"] if name in ("00-ready", "01-paused") else ["designer", "neuron-lab"]
        parent = row_for(lab, worker, "designer" if hidden else "neuron-lab", windows, expected)
        actual = confirmed(session, {lab: parent, designer: neighbour}, known)[lab]
        if original is None:
            original = api.inspect(designer)
            verify_state(original, 1, False)
        require(api.inspect(designer) == original, f"Neighbour changed at {name}")
        stages[name] = actual
        if observe and browser:
            browser.observe(actual)
        return expected["run"]

    point("00-ready", observe=True)
    require(not session.api()["runs"], "Unexpected initial job")
    first = point("01-paused", "01-step", phase="paused", observe=True)
    point("02-hidden", "02-hide", phase="paused", run_id=first["id"], hidden=True, observe=True)
    require(not session.api()["runs"], "The laboratory created a background job")
    # These are two real consoles with different control channels. Restart
    # the dispatcher while one is paused at zero and the other at one.
    ticket = submit(paused=True)
    key = session.api(ticket)["id"]
    require(session.wait(key, "paused")["ticks"] == 0, "Queue worker started without confirmation")
    marker = session.run_dir(key) / "started"
    pid = marker.read_text(encoding="ascii").strip()
    require(uint64(pid) and pid not in {first["pid"], str(worker.pid), neighbour["pid"]},
            "The laboratory console was mistaken for a queue worker")
    stop(session.manager)
    session.api(status=503)
    point("03-offline", "03-offline", phase="paused", run_id=first["id"], hidden=True)
    session.start_manager()
    require(session.wait(key, "paused")["ticks"] == 0 and marker.read_text(encoding="ascii").strip() == pid,
            "Dispatcher restart replaced or advanced the queue worker")
    point("04-online", "04-online", phase="paused", run_id=first["id"], hidden=True)
    require(stages["02-hidden"] == stages["04-online"] and
            records["02-hidden"] == records["03-offline"] == records["04-online"],
            "Restart changed the hidden laboratory")
    session.api(command("resume", id=key))
    session.wait(key, "completed")
    independent = session.verify(key)
    returned = point("05-returned", "05-show", phase="paused", run_id=first["id"])
    require(returned == first, "A different console resumed after the scenario switch")
    point("06-completed", "06-resume", phase="completed", run_id=first["id"], observe=True)
    second = point("07-paused", "07-step", phase="paused", observe=True)
    require(second["id"] != first["id"], "Second console reused a run UUID")
    point("08-cancelled", "08-cancel", phase="cancelled", run_id=second["id"], observe=True)
    if browser:
        browser.check()
    require([row["id"] for row in session.api()["runs"]] == [key] and session.find(key)["state"] == "completed",
            "Stopping the laboratory affected the independent queue")
    (steps / "09-exit").touch(exist_ok=False)
    require(worker.wait(timeout=15) == 0, "Laboratory did not exit normally")
    log = (steps.parent / "tests.log").read_text(encoding="utf-8").splitlines()
    require(log[-1:] == ["DONE portal"] and all(line.startswith("OK ") for line in log[:-1]),
            "Incomplete Qt evidence")
    require(api.inspect(designer) == original and fig5(base / "desktop-01/Fig5") == fig5(project) == files,
            "Laboratory affected the neighbouring project or the inputs")

    done, cancelled = [steps.parent / records[name]["directory"] for name in ("06-completed", "08-cancelled")]
    require(done != cancelled, "Laboratory recordings share a directory")
    data = args.portal.parent / "data"
    columns = read(data / "Fig5.json")["columns"]
    archive = zlib.decompress((data / "Fig5.dat").read_bytes()[4:])
    actual, complete = trace(done, 3200, archive, columns)
    partial, stopped = trace(cancelled, 1, archive, columns)
    measured = verify(actual, archive, 1)
    require(measured["sha256"] == independent["sha256"] and partial == actual[:72] and
            (done / "trace.bin").read_bytes().startswith((cancelled / "trace.bin").read_bytes()),
            "Lab, independent console and cancelled prefix disagree")
    if args.out:
        export(done, args.out / "completed", base)
        export(cancelled, args.out / "cancelled", base)
        (args.out / "qt.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    return dict(status="passed", browser=args.browser, gui_sha256=sha(args.gui), driver_sha256=sha(args.driver),
                console_sha256=sha(args.console), qt_checks=len(log)-1, designer=original, observations=stages,
                completed=complete, cancelled=stopped, comparison=measured, columns=columns,
                queue=dict(independent, id=key, pid=pid), checks=[
                    "two GUI parents", "idle catalogue Fig5", "pause at tick 1", "child PID",
                    "hidden laboratory", "separate queue worker", "offline pause", "dispatcher restart",
                    "same worker after return", "3200 ticks", "nine named signals", "archive comparison",
                    "queue agreement", "new run UUID", "stop at tick 1", "exact cancelled prefix",
                    "normal child exits", "unchanged neighbouring Designer", "unchanged inputs"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("driver", "gui", "console", "portal", "dispatcher", "project")
    for name in paths:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    for name in paths:
        setattr(args, name, getattr(args, name).resolve(strict=True))
    files = fig5(args.project)
    with DesktopTemp(prefix="nm-l-") as root, ExitStack() as stack:
        report = exercise(args, Path(root).resolve(), stack, files)
    require(fig5(args.project) == files, "Original Fig5 inputs changed")
    output = json.dumps(report, indent=2)
    if args.out:
        (args.out / "lab-session.json").write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
