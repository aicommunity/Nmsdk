"""Exercise native application exit with a hidden, paused Fig5 laboratory."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import zlib

from designer_integration import Designer, valid_uuid, verify_state
from desktop_integration import DesktopTemp, environment, fig5, launch, uint64
from dispatch_integration import Session, command, read, require, sha, submit, until
from lab_reopen import reopen, series_exit
from lab_session import checkpoint, confirmed, export, row_for, rows, start_lab, trace


def child_exited(stack, pid, console):
    """Observe the original private process, without granting termination rights."""
    require(uint64(pid) and 1 < int(pid) < 2**32, "Invalid worker PID")
    if os.name == "nt":
        import ctypes
        import _winapi
        handle = _winapi.OpenProcess(0x101000, False, int(pid))  # SYNCHRONIZE | QUERY_LIMITED_INFORMATION
        stack.callback(_winapi.CloseHandle, handle)
        name = ctypes.create_unicode_buffer(32768)
        size = ctypes.c_uint(len(name))
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        if not kernel.QueryFullProcessImageNameW(ctypes.c_void_p(handle), 0, name, ctypes.byref(size)):
            raise ctypes.WinError(ctypes.get_last_error())
        image = Path(name.value)
        exited = lambda: _winapi.WaitForSingleObject(handle, 0) == 0
    else:
        import select
        handle = os.pidfd_open(int(pid))
        stack.callback(os.close, handle)
        image = Path(f"/proc/{pid}/exe")
        exited = lambda: bool(select.select([handle], [], [], 0)[0])
    require(image.resolve(strict=True) == console and not exited(), "Unexpected laboratory worker")
    return exited


def exercise(args, base, stack, files, blocked):
    instances = base / "instances"
    for folder in (instances, base / "ipc"):
        folder.mkdir(mode=0o700)
    session = Session(base, args.portal, args.dispatcher, args.console, args.project)
    session.env = environment(base, instances)
    known = {}
    designer = launch(stack, args.gui, instances, files, known)
    lab, steps, project = start_lab(stack, args, instances, files, known, mode="exit")
    if blocked:
        (steps / "fault.flag").touch(exist_ok=False)
    worker = known[lab][0]
    stack.callback(session.close)
    session.start_manager()
    session.start_web()
    api = Designer(session, known)
    neighbour = row_for(designer, known[designer][0], "designer", ["designer"])
    qt, observations = {}, {}

    def point(name, signal=None, *, phase="paused", hidden=True, switching=False):
        snap = checkpoint(steps, worker, name, signal)
        qt[name] = snap
        view = snap["lab"]
        require(snap["parent"] == str(worker.pid) and snap["visible"] is not hidden and
                view == dict(view="project", project=opening, label="Fig5", run=view["run"]),
                f"Wrong parent or project at {name}")
        if phase:
            run = view["run"]
            require(snap["ticks"] == 1 and valid_uuid(run["id"]) and
                    run == dict(id=run["id"], pid=snap["child"], phase=phase, ticks=1,
                                hz=8000, point=0, points=0), f"Wrong lab status at {name}")
            if phase == "paused":
                require(uint64(snap["child"]), "No child at pause")
            else:
                require(snap["child"] == "", f"Unexpected live worker at {name}")
        else:
            require(view["run"] is None and snap["ticks"] == 0 and not snap["child"], "Expected idle lab")
        windows = ["designer", "neuron-lab"] if hidden else ["neuron-lab"]
        row = row_for(lab, worker, "designer" if hidden else "neuron-lab", windows, view)
        row["switching"] = switching
        observations[name] = confirmed(session, {lab: row, designer: neighbour}, known)[lab]
        return snap

    opening = read(steps / "00-ready.json")["lab"]["project"]
    require(valid_uuid(opening), "Wrong laboratory project UUID")
    point("00-ready", phase=None, hidden=False)
    original = api.inspect(designer)
    verify_state(original, 1, False)
    key = session.api(submit(paused=True))["id"]
    session.wait(key, "paused")
    marker = session.run_dir(key) / "started"
    queue_pid = marker.read_text(encoding="ascii").strip()

    def independent():
        runs = session.api()["runs"]
        require(len(runs) == 1 and runs[0]["id"] == key and runs[0]["state"] == "paused"
                and runs[0]["ticks"] == 0 and marker.read_text(encoding="ascii").strip() == queue_pid,
                "Exit affected the independent queue")
        require(known[designer][0].poll() is None and api.inspect(designer) == original,
                "Exit affected the independent Designer")

    paused = point("01-paused", "01-step", hidden=False)
    pid = paused["child"]
    require(uint64(queue_pid) and len({queue_pid, pid, str(worker.pid), neighbour["pid"]}) == 4,
            "Expected four distinct GUI and worker PIDs")
    console = base / "lab/runtime/Release" / args.console.name
    require(sha(console) == sha(args.console), "Different console in private profile")
    exited = child_exited(stack, pid, console)
    require(re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9]{3}-[0-9a-f]{5}", paused["directory"]),
            "Unexpected native recording directory")
    folder = steps.parent / paused["directory"]
    raw = folder / "trace.bin"
    document = folder / "experiment.json"
    first = raw.read_bytes()
    require(len(first) == 240 and not document.exists(), "Expected an unpublished native first tick")
    hidden = point("02-hidden", "02-hide")
    require(hidden == dict(paused, visible=False), "Hiding the lab changed its worker")
    require(point("03-question", "03-ask", switching=True) == hidden, "Exit prompt changed the laboratory")
    independent()
    require(point("03-declined", "03-no") == hidden and not exited() and raw.read_bytes() == first
            and not document.exists(), "Declining exit did not preserve the hidden laboratory")
    independent()

    if blocked:
        # A non-file occupies the precise final metadata path. Even a privileged
        # test runner cannot replace it by opening a file for writing.
        document.mkdir()
        failed = point("04-blocked", "04-yes", phase="failed")
        require(failed["lab"]["run"]["id"] == paused["lab"]["run"]["id"] and
                failed["directory"] == paused["directory"] and document.is_dir() and
                raw.read_bytes() == first and exited() and (instances / (lab + ".lock")).is_file(),
                "Storage failure lost a tick, exited the GUI or replaced the worker")
        independent()
        document.rmdir()
        # One byte changed, same length. Refuse publication and leave the
        # external version intact until the acknowledged bytes are restored.
        changed = first[:-1] + bytes([first[-1] ^ 1])
        raw.write_bytes(changed)
        require(point("04-conflict", "04-conflict", phase="failed") == failed and
                raw.read_bytes() == changed and not document.exists(), "Retry certified a different trace")
        independent()
        raw.write_bytes(first)
    (steps / ("05-retry" if blocked else "04-yes")).touch(exist_ok=False)
    code = worker.wait(timeout=30)
    log = (steps.parent / "tests.log").read_text(encoding="utf-8").splitlines()
    require(code == 0 and log[-1:] == ["DONE exit"] and all(line.startswith("OK ") for line in log[:-1]),
            f"Native exit failed ({code}): {log[-6:]}")
    require(log.count("OK stop question defaults to No") == 2 and
            log.count("OK storage warning") == 2 * int(blocked) and
            "OK normal stop preserved acknowledged sample" in log, "Incomplete native exit checks")
    require(exited(), "Console outlived its parent")
    final = read(steps / "05-exit.json")
    qt["05-exit"] = final
    stopped = dict(paused["lab"]["run"], phase="cancelled", pid="")
    require(final == dict(hidden, child="", lab=dict(hidden["lab"], run=stopped)),
            "Final Qt recording differs from the acknowledged run")
    until(lambda: not (instances / (lab + ".lock")).exists() and rows(session) == {designer: neighbour}, 15)
    independent()
    require([p for p in steps.parent.rglob("experiment.json")] == [document] and
            valid_uuid(read(document)["runId"]) and raw.read_bytes() == first, "Invalid stopped recording")
    data = args.portal.parent / "data"
    columns = read(data / "Fig5.json")["columns"]
    archive = zlib.decompress((data / "Fig5.dat").read_bytes()[4:])
    selected, info = trace(folder, 1, archive, columns)
    ref = read(folder / "reference.json")
    require(info["width"] == 30 and selected == archive[:72] and ref["columns"] == columns and
            ref["kind"] == "archive" and ref["rows"] == 3200 and ref["hz"] == 8000,
            "Archived first tick or reference differs from Fig5")
    verdict = reopen(args, files, folder)
    independent()
    session.api(command("resume", id=key))
    session.wait(key, "completed")
    result = session.verify(key)
    require((session.run_dir(key) / "output/trace.bin").read_bytes()[:72] == selected,
            "Independent queue disagrees with the first tick")
    require(fig5(base / "desktop-01/Fig5") == fig5(project) == files and api.inspect(designer) == original,
            "Original project changed")
    if args.out:
        out = args.out / ("retry" if blocked else "normal")
        export(folder, out / "cancelled", base)
        (out / "first.bin").write_bytes(first)
        (out / "qt.json").write_text(json.dumps(qt, indent=2) + "\n", encoding="utf-8")
        (out / "qt.log").write_text("\n".join(log) + "\n", encoding="utf-8")
    return dict(observations=observations, qt_checks=len(log)-1, blocked=blocked, parent_exit=code,
                worker_exited=exited(), registration_removed=True, designer=original,
                first_sha256=hashlib.sha256(first).hexdigest(), cancelled=info, reopened=verdict,
                queue=dict(result, id=key, pid=queue_pid))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("driver", "gui", "console", "portal", "dispatcher", "project"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    for name in ("driver", "gui", "console", "portal", "dispatcher", "project"):
        setattr(args, name, getattr(args, name).resolve(strict=True))
    files = fig5(args.project)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    cases = {}
    for case in ("normal", "retry"):
        with DesktopTemp(prefix="nm-x-") as root, ExitStack() as stack:
            cases[case] = exercise(args, Path(root).resolve(), stack, files, case == "retry")
        require(fig5(args.project) == files, "Original Fig5 inputs changed")
    require(cases["normal"]["first_sha256"] == cases["retry"]["first_sha256"],
            "Retry changed first-tick bytes")
    series = series_exit(args, files)
    require(fig5(args.project) == files, "Series changed Fig5 inputs")
    report = dict(status="passed", cases=cases, series=series, gui_sha256=sha(args.gui),
                  driver_sha256=sha(args.driver), console_sha256=sha(args.console),
                  checks=["visible Designer and hidden lab", "exit prompt freezes discovery", "No preserves worker",
                          "Yes stops worker", "normal child exit", "normal parent exit", "registration removed",
                          "failed archive blocks exit", "warning and retry", "one recording per parent",
                          "30 original fields", "nine archived signals", "same independent queue",
                          "independent Designer unchanged", "unchanged inputs", "same-size trace conflict",
                          "native archive reader", "series stop after final block", "resume remaining point"])
    text = json.dumps(report, indent=2)
    if args.out:
        (args.out / "lab-exit.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
