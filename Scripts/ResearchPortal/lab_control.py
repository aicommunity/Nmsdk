"""Control the same Fig5 laboratory console from Qt and the local portal."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import re
import urllib.error
import urllib.request
import uuid
import zlib

from designer_integration import Designer, valid_uuid, verify_state
from designer_steps import verify
from desktop_integration import DesktopTemp, environment, fig5, launch, uint64
from dispatch_integration import Session, command, read, require, sha, stop, submit
from lab_session import checkpoint, confirmed, export, row_for, start_lab, trace


def address(state):
    return {name: state[name] for name in ("id", "pid", "project", "runId")}


def mutation(state, action):
    return command(action, **address(state), control=state["control"])


def receipt(body):
    return dict(body, action="labReceipt", operation=body["action"])


def validate(body, reply):
    operation = body.get("operation", body["action"])
    expected = dict(**address(body), ok=True, version=1, operation=operation,
                    replayed=body["action"] == "labReceipt")
    fields = {"actor", "command", "control", "phase", "ticks", "hz", "childPid"}
    require(set(reply) == expected.keys() | fields and all(reply[k] == v for k, v in expected.items())
            and reply["ok"] is True and reply["replayed"] is expected["replayed"]
            and type(reply["version"]) is int and valid_uuid(reply["control"])
            and type(reply["ticks"]) is int and 0 <= reply["ticks"] <= 3200
            and type(reply["hz"]) is int and reply["hz"] == 8000, f"Bad {operation} reply: {reply}")
    live = reply["phase"] in ("running", "paused", "pausing")
    require((uint64(reply["childPid"]) if live else reply["childPid"] == "") and
            ((reply["actor"] == "desktop" and reply["command"] == "") or
             (reply["actor"] == "portal" and valid_uuid(reply["command"]))),
            f"Bad laboratory PID or actor: {reply}")
    if operation != "labStatus":
        phases = {"labStep": ("running",), "labPause": ("pausing", "paused"),
                  "labResume": ("running",), "labCancel": ("stopping",)}
        require(reply["phase"] in phases[operation] and reply["actor"] == "portal"
                and reply["control"] != body["control"] and reply["command"] == body["command"],
                f"Wrong {operation} acknowledgement: {reply}")


def exercise(args, base, stack, files):
    instances = base / "instances"
    for directory in (instances, base / "ipc"):
        directory.mkdir(mode=0o700)
    session = Session(base, args.portal, args.dispatcher, args.console, args.project)
    session.env = environment(base, instances)
    known = {}
    designer = launch(stack, args.gui, instances, files, known)
    lab, steps, project = start_lab(stack, args, instances, files, known, mode="control")
    worker = known[lab][0]
    stack.callback(session.close)
    session.start_manager()
    session.start_web()
    inspector = Designer(session, known)
    browser = None
    if args.browser:
        from lab_control_browser import LabControlBrowser
        browser = LabControlBrowser(stack, args, session)
    elif args.out:
        args.out.mkdir(parents=True, exist_ok=False)

    neighbour = row_for(designer, known[designer][0], "designer", ["designer"])
    idle = read(steps / "00-ready.json")["lab"]
    require(valid_uuid(idle["project"]) and idle == dict(view="project", project=idle["project"],
            label="Fig5", run=None), "Expected an idle catalogue Fig5")
    records, stages, states, actions, refusals = {}, {}, {}, {}, []

    def post(body, error=None):
        headers = {"X-NeuroModeler": "portal", "Origin": session.url.rstrip("/"),
                   "Content-Type": "application/json"}
        request = urllib.request.Request(session.url + "api/lab", json.dumps(body).encode(), headers)
        try:
            response = session.http.open(request, timeout=10)
        except urllib.error.HTTPError as failure:
            response = failure
        with response:
            data = json.load(response)
            require(response.headers.get_content_type() == "application/json", "Non-JSON control response")
            if error:
                if error == "instance_unavailable":
                    require(response.code == 503 and data == dict(ok=False, error=error), f"Wrong PID refusal: {data}")
                else:
                    require(response.code == 409 and data == dict(ok=False, version=1, id=lab,
                            pid=str(worker.pid), error=error), f"Expected {error}, received {data}")
                refusals.append(dict(request=body, response=data))
            else:
                require(response.code == 200 and data.get("ok") is True,
                        f"Unexpected {body['action']} response {response.code}: {data}")
            return data

    def status(state):
        body = dict(action="labStatus", **address(state))
        reply = post(body)
        validate(body, reply)
        return reply

    def act(state, verb, **options):
        action = "lab" + verb.capitalize()
        if browser:
            body, reply = getattr(browser, verb)(state, **options)
        else:
            body = mutation(state, action)
            reply = post(body)
        require(valid_uuid(body["command"]) and body == dict(action=action, **address(state),
                control=state["control"], command=body["command"]), f"Wrong {action} target")
        validate(body, reply)
        require(reply["ticks"] >= state["ticks"] and (verb == "cancel" or reply["childPid"] == state["childPid"]),
                f"Changed worker in {action}")
        proof = post(receipt(body))
        require(proof == dict(reply, replayed=True), f"Receipt mismatch for {action}")
        actions[action] = dict(request=body, response=reply, receipt=proof)
        return body, reply

    def point(name, signal=None, phase="paused", *, ticks=None, previous=None, portal=None,
              hidden=False, select=False, observe=True):
        qt = checkpoint(steps, worker, name, signal)
        records[name] = qt
        run = qt["lab"]["run"]
        require(qt["parent"] == str(worker.pid) and qt["visible"] is not hidden
                and qt["lab"] == dict(idle, run=run) and (ticks is None or qt["ticks"] == ticks),
                f"Unexpected Qt state at {name}: {qt}")
        if phase:
            live = phase in ("running", "paused")
            require(valid_uuid(run["id"]) and run == dict(id=run["id"], pid=qt["child"], phase=phase,
                    ticks=qt["ticks"], hz=8000, point=0, points=0) and
                    (uint64(qt["child"]) and qt["child"] not in (str(worker.pid), neighbour["pid"], queue_pid)
                     if live else qt["child"] == "") and
                    re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9]{3}-[0-9a-f]{5}", qt["directory"]),
                    f"Wrong recording or worker at {name}: {qt}")
            if previous:
                require(run["id"] == previous["runId"] and (not live or run["pid"] == previous["childPid"]),
                        f"Worker changed at {name}")
        else:
            require(run is None and qt["child"] == "", "Unexpected initial console")
        if name == "07-offline":
            return
        # A running child may advance between the Qt checkpoint, discovery and POST.
        if phase != "running":
            windows = ["neuron-lab"] if name[:2] < "06" else ["designer", "neuron-lab"]
            parent = row_for(lab, worker, "designer" if hidden else "neuron-lab", windows, qt["lab"])
            stages[name] = confirmed(session, {lab: parent, designer: neighbour}, known)[lab]
            if not phase:
                return
            require(inspector.inspect(designer) == original, f"Neighbour changed at {name}")
            check_queue()
        current = status(dict(id=lab, pid=str(worker.pid), project=idle["project"], runId=run["id"]))
        require(current["phase"] == phase and current["childPid"] == qt["child"] and
                (current["ticks"] >= qt["ticks"] if phase == "running" else current["ticks"] == qt["ticks"])
                and current["actor"] == ("portal" if portal else "desktop")
                and current["command"] == (portal["command"] if portal else ""),
                f"Qt and labStatus disagree at {name}: {current}")
        states[name] = current
        if browser and observe:
            if select:
                browser.select(stages[name])
            browser.observe(current)
        return current

    def check_queue():
        rows = session.api()["runs"]
        require(len(rows) == 1 and rows[0]["id"] == key and rows[0]["state"] == "paused"
                and rows[0]["ticks"] == 0 and marker.read_text(encoding="ascii").strip() == queue_pid,
                "Laboratory control affected the independent queue")

    point("00-ready", phase=None, ticks=0)
    original = inspector.inspect(designer)
    verify_state(original, 1, False)
    require(not session.api()["runs"], "Unexpected initial job")
    key = session.api(submit(paused=True))["id"]
    session.wait(key, "paused")
    marker = session.run_dir(key) / "started"
    queue_pid = marker.read_text(encoding="ascii").strip()
    require(uint64(queue_pid) and queue_pid not in (str(worker.pid), neighbour["pid"]), "Wrong queue PID")
    first = point("01-paused", "01-step", ticks=1, select=True)
    post(dict(mutation(first, "labStep"), pid=first["childPid"]), "instance_unavailable")
    post(dict(mutation(first, "labStep"), project=str(uuid.uuid4())), "project_changed")
    post(mutation(first, "labPause"), "invalid_transition")
    post(receipt(mutation(first, "labStep")), "receipt_missing")
    require(status(first) == first, "A rejected command changed the laboratory")

    step, ack = act(first, "step", lose_reply=True)
    stepped = point("02-stepped", "02-web-step", ticks=2, previous=first, portal=step)
    require(post(step) == dict(ack, replayed=True), "Duplicate step did not return the original receipt")
    post(dict(step, action="labResume"), "command_conflict")
    post(dict(receipt(step), control=stepped["control"]), "command_conflict")
    post(mutation(first, "labStep"), "revision_conflict")
    require(status(stepped) == stepped, "Retry caused an extra step")

    running = point("03-running", "03-play", "running", previous=stepped, observe=False)
    require(running["ticks"] > 2 and running["control"] != stepped["control"], "Stale native resume")
    pause, _ = act(running, "pause")
    paused = point("04-paused", "04-web-pause", previous=running, portal=pause)
    require(running["ticks"] <= paused["ticks"] < 3199, "Did not pause in time")
    late = mutation(paused, "labResume")
    manual = point("05-manual", "05-step", ticks=paused["ticks"] + 1, previous=paused)
    post(late, "revision_conflict")
    require(status(manual) == manual, "Delayed resume advanced the manual step")

    tick = manual["ticks"]
    hidden = point("06-hidden", "06-hide", previous=manual, ticks=tick, hidden=True, observe=False)
    require(hidden["control"] != manual["control"], "Hiding the laboratory retained its control token")
    post(mutation(hidden, "labStep"), "lab_unavailable")
    stop(session.manager)
    session.api(status=503)
    point("07-offline", "07-offline", previous=hidden, ticks=tick, hidden=True, observe=False)
    session.start_manager()
    session.wait(key, "paused")
    restored = point("08-online", "08-online", previous=hidden, ticks=tick, hidden=True, observe=False)
    require(records["06-hidden"] == records["07-offline"] == records["08-online"] and restored == hidden,
            "Dispatcher restart affected the hidden worker")
    post(mutation(restored, "labResume"), "lab_unavailable")
    returned = point("09-returned", "09-show", previous=restored, ticks=tick, select=True)
    require(returned["control"] not in (manual["control"], hidden["control"]), "Reused control after switch")
    post(mutation(manual, "labResume"), "revision_conflict")
    require(post(receipt(step)) == dict(ack, replayed=True) and status(returned) == returned,
            "Receipt lost on restart or advanced the current run")
    resume, _ = act(returned, "resume")
    done = point("10-completed", "10-web-resume", "completed", previous=returned, ticks=3200, portal=resume)

    second = point("11-paused", "11-step", ticks=1, select=True)
    require(second["runId"] != first["runId"] and second["control"] != done["control"], "Reused run identity")
    post(mutation(done, "labStep"), "run_changed")
    require(post(step) == dict(ack, replayed=True) and status(second) == second, "Step crossed run boundary")
    if browser:
        browser.cancel(second, decline=True)
        require(status(second) == second, "Declining cancellation changed the worker")
    cancel, _ = act(second, "cancel")
    stopped = point("12-cancelled", "12-web-cancel", "cancelled", ticks=1, previous=second, portal=cancel)
    require(status(stopped) == stopped, "Cancellation was not stable")
    if browser:
        browser.check()
    (steps / "13-exit").touch(exist_ok=False)
    require(worker.wait(timeout=15) == 0, "Laboratory did not exit normally")
    log = (steps.parent / "tests.log").read_text(encoding="utf-8").splitlines()
    require(log[-1:] == ["DONE control"] and all(row.startswith("OK ") for row in log[:-1]),
            "Incomplete native control evidence")
    check_queue()
    session.api(command("resume", id=key))
    session.wait(key, "completed")
    independent = session.verify(key)
    require(inspector.inspect(designer) == original and fig5(base / "desktop-01/Fig5") == fig5(project) == files,
            "The laboratory affected the neighbouring project or inputs")

    full, partial = [steps.parent / records[k]["directory"] for k in ("10-completed", "12-cancelled")]
    data = args.portal.parent / "data"
    columns = read(data / "Fig5.json")["columns"]
    archive = zlib.decompress((data / "Fig5.dat").read_bytes()[4:])
    actual, complete = trace(full, 3200, archive, columns)
    prefix, cancelled = trace(partial, 1, archive, columns)
    measured = verify(actual, archive, 1)
    require(measured["sha256"] == independent["sha256"] and actual[:72] == prefix and
            (full / "trace.bin").read_bytes().startswith((partial / "trace.bin").read_bytes()) and
            complete["width"] == cancelled["width"] == 30, "Disagreement between the laboratory and the queue")
    if args.out:
        export(full, args.out / "completed", base)
        export(partial, args.out / "cancelled", base)
        (args.out / "qt.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    return dict(status="passed", browser=args.browser, qt_checks=len(log)-1, driver_sha256=sha(args.driver),
                gui_sha256=sha(args.gui), console_sha256=sha(args.console), designer=original,
                observations=stages, states=states, actions=actions, refusals=refusals,
                completed=complete, cancelled=cancelled, comparison=measured, columns=columns,
                queue=dict(independent, id=key, pid=queue_pid), checks=[
                    "independent Designer", "paused queue at zero", "native first step", "worker PID refused",
                    "wrong project", "invalid pause", "missing receipt", "portal step", "duplicate replay",
                    "command conflict", "stale control", "native playback", "portal pause", "native step",
                    "late resume refused", "hidden worker read only", "dispatcher restart", "same PID after return",
                    "receipt survived restart", "portal resume", "3200 ticks", "new run UUID", "old run refused",
                    "portal cancellation", "one tick prefix", "unchanged inputs", "independent queue agreement"])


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
    with DesktopTemp(prefix="nm-c-") as root, ExitStack() as stack:
        report = exercise(args, Path(root).resolve(), stack, files)
    require(fig5(args.project) == files, "Original Fig5 inputs changed")
    output = json.dumps(report, indent=2)
    if args.out:
        (args.out / "lab-control.json").write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
