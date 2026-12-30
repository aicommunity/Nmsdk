"""Drive the same in-process Fig5 calculations through real Qt controls and the local portal."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import shutil
from xml.etree import ElementTree
import zlib

from background_designer import ADDRESS, VARIANT, refused, request, source, source_id
from designer_integration import Designer, edit, project_files, valid_uuid, verify_state
from designer_steps import verify
from desktop_integration import DesktopTemp, environment, fig5, launch, uint64
from dispatch_integration import Session, command, read, require, sha, stop, until
from live_designer import step
from save_designer import operation, snapshot


def start(state, interactive=False):
    row, = state["channels"]
    return command("applicationStart", reset=True, channel=row["channel"], amplitude=row["amplitude"],
                   **{key: state[key] for key in ADDRESS}, **({"mode": "interactive"} if interactive else {}))


def control(run, action):
    return command(action, runId=run["runId"], control=run["control"],
                   **{key: run["source"][key] for key in (*ADDRESS, "channel")})


def checked(reply, state, message=None):
    expected = dict(ok=True, version=1, id=state["id"], pid=state["pid"], run=reply.get("run"))
    if message:
        expected["replayed"] = False
    require(reply == expected and reply["ok"] is True and type(reply["version"]) is int
            and (not message or reply["replayed"] is False), f"Invalid application reply: {reply}")
    run = reply["run"]
    if run is None and not message:
        return None
    extras = {"mode", "stimuli", "applied", "unconfirmed"} if "mode" in run else set()
    interactive = bool(extras)
    if run["phase"] == "completed":
        extras.add("receiptSha256")
        require(re.fullmatch("[0-9a-f]{64}", run["receiptSha256"]), "Invalid issued receipt digest")
    if "replayOf" in run:
        extras.update({"replayOf", "originalReceiptSha256", "comparison", "firstDifference"})
        phase = run["phase"]
        verdict = run["comparison"]
        detail = run["firstDifference"]
        require(uint64(run["replayOf"]) and run["replayOf"] != run["runId"]
                and re.fullmatch("[0-9a-f]{64}", run["originalReceiptSha256"])
                and (verdict in ("match", "different") if phase == "completed" else
                     verdict == ("pending" if phase in ("paused", "running") else "unavailable"))
                and isinstance(detail, str) and len(detail) <= 512 and bool(detail) == (verdict == "different"),
                "Invalid replay comparison")
    require(set(run) == {*extras, "runId", "source", "phase", "ticks", "initiatedBy", "actor", "command",
                         "control", "artifactSha256", "error"} and uint64(run["runId"])
            and valid_uuid(run["control"]) and valid_uuid(run["command"]) and run["error"] == ""
            and run["actor"] in ("window", "browser") and run["initiatedBy"] in ("window", "browser"),
            f"Unexpected application run {run}")
    origin = run["source"]
    require(set(origin) == {*ADDRESS, "channel", "command", "amplitude", "dirty", "modelSha256"}
            and valid_uuid(origin["command"]) and origin["id"] == state["id"] and origin["pid"] == state["pid"]
            and type(origin["amplitude"]) in (int, float) and type(origin["dirty"]) is bool
            and re.fullmatch("[0-9a-f]{64}", origin["modelSha256"]), f"Invalid source {origin}")
    phase, ticks = run["phase"], run["ticks"]
    require(phase in ("paused", "running", "completed", "cancelled") and type(ticks) is int
            and 0 <= ticks <= 3200 and (ticks == 3200) == (phase == "completed")
            and (re.fullmatch("[0-9a-f]{64}", run["artifactSha256"]) if phase in ("completed", "cancelled")
                 else run["artifactSha256"] == ""), f"Invalid application boundary {run}")
    if interactive:
        rows = run["stimuli"]
        require(run["mode"] == "interactive" and isinstance(rows, list) and len(rows) <= 128 and
                type(run["applied"]) is int and type(run["unconfirmed"]) is int and run["unconfirmed"] == 0,
                f"Invalid interactive counts: {run}")
        seen = {origin["command"]}
        for event in rows:
            require(set(event) == {"actor", "command", "tick", "amplitude"} and
                    valid_uuid(event["command"]) and event["command"] not in seen and
                    event["actor"] in ("window", "browser") and type(event["tick"]) is int and
                    0 <= event["tick"] < 3200 and type(event["amplitude"]) in (int, float) and
                    0 <= event["amplitude"] <= 1, f"Invalid interactive command: {event}")
            if event["command"] == run["command"]:
                require(event is rows[-1] and event["actor"] == run["actor"],
                        "Last application command disagrees with the stimulus list")
            seen.add(event["command"])
        require(run["applied"] == sum(event["tick"] < ticks for event in rows),
                f"Wrong number of changes before tick {ticks}")
    if message:
        require(run["actor"] == "browser" and run["command"] == message["command"],
                "Application command was not attributed to the portal")
    return run


def current(api, state):
    return checked(api.post(dict(action="application", id=state["id"], pid=state["pid"])), state)


def advance(previous, run, actor, phase):
    require(all(run[key] == previous[key] for key in ("runId", "source", "initiatedBy"))
            and run["phase"] == phase and run["actor"] == actor and run["ticks"] >= previous["ticks"]
            and run["control"] != previous["control"] and run["command"] != previous["command"],
            f"Unexpected transition to {phase}: {run}")


def prepared(folder, run, state, actor, exe, interactive=False):
    """Reconstruct the request using the live address and the actual bytes in both XML files."""
    origin = run["source"]
    mode = "interactive" if interactive else "fixed"
    controls = [dict(object="PGenerator", parameter="Amplitude", unit="1")] if interactive else []
    require((run.get("mode") == "interactive" and run["stimuli"] == [] and
             run["applied"] == run["unconfirmed"] == 0) if interactive else "mode" not in run,
            "Reset in the wrong mode or with stale commands")
    expected = source(dict(start(state), command=run["command"]), state["dirty"])
    require(run["phase"] == "paused" and run["ticks"] == 0 and run["initiatedBy"] == run["actor"] == actor
            and origin == dict(expected, modelSha256=origin["modelSha256"]), "Wrong application at reset")
    ids = read(folder / "identity.json")
    require(set(ids) == {"version", "owner", "machine"} and ids["version"] == 1
            and uint64(ids["owner"]) and uint64(ids["machine"]), "Wrong owner or machine")
    home = folder / run["runId"]
    frozen = home / "snapshot"
    names = ("Model_00.xml", "Parameters_00.xml")
    require({p.name for p in frozen.iterdir()} == set(names) and not (home / "receipt.json").exists(),
            "Missing snapshot or premature receipt")
    files = []
    for name in names:
        xml = frozen / name
        amplitude, = ElementTree.parse(xml).findall(".//PGenerator/Parameters/Amplitude")
        require(float(amplitude.text) == origin["amplitude"], f"Wrong live amplitude in {name}")
        files.append(dict(path=name, bytes=xml.stat().st_size, sha256=sha(xml)))
    raw = b"\0".join((frozen / name).read_bytes() for name in names)
    require(hashlib.sha256(raw).hexdigest() == origin["modelSha256"], "Model digest mismatch")
    inputs = read(home / "inputs.json")
    require(inputs["version"] == 1 and inputs["applicationVersion"].strip() and inputs["source"] == origin
            and inputs["files"] == files and inputs["reset"] is True and inputs["experiment"] == VARIANT
            and inputs["channelIndex"] == inputs["startTimeSeconds"] == 0
            and inputs["frequencyHz"] == 8000 and inputs["targetTicks"] == 3200
            and inputs["generator"] == dict(amplitude=origin["amplitude"], frequencyHz=5,
                                             delaySeconds=0.1, pulseSeconds=0.001), "Wrong input descriptor")
    record = read(home / "request.json")
    require(record["format"] == "NeuroModeler.Experiment/1" and record["changeCount"] == "0"
            and record["changes"] == [] and "result" not in record
            and record["initial"] == dict(experiment=VARIANT, source=origin, engineSha256=sha(exe),
                                          snapshotSha256=sha(home / "inputs.json"))
            and record["run"] == dict(runId=run["runId"], ownerId=ids["owner"], machineId=ids["machine"],
                                      instanceId=state["id"], projectId=source_id(state["project"]),
                                      revision=source_id(state["revision"]), execution="application",
                                      mode=mode, initiatedBy=actor)
            and record["channels"] == [dict(channelId=source_id(origin["channel"]), frequencyHz=8000,
                                             targetTicks="3200", controls=controls)], "Invalid live request")
    return {p: sha(p) for p in (folder / "identity.json", home / "request.json", home / "inputs.json",
                               *(frozen / name for name in names))}


def finished(folder, run, binding, data, prefix=None):
    home = folder / run["runId"]
    require(all(sha(path) == digest for path, digest in binding.items()), "Run inputs changed after reset")
    receipt = read(home / "receipt.json")
    if run["phase"] == "completed":
        require(run["receiptSha256"] == sha(home / "receipt.json"), "Issued receipt digest changed")
    require(read(home / "binding.json") == dict(version=1, runId=run["runId"],
            requestSha256=sha(home / "request.json"), receiptSha256=sha(home / "receipt.json")),
            "Missing independent binding for the fixed result")
    result = receipt.pop("result")
    count = run["ticks"]
    channel = source_id(run["source"]["channel"])
    manifest = home / "output/manifest.json"
    trace = home / "output/trace.bin"
    require(receipt == read(home / "request.json") and sha(manifest) == run["artifactSha256"]
            and result == dict(runId=run["runId"], outcome=run["phase"], artifactSha256=sha(manifest),
                               channels=[dict(channelId=channel, completedTicks=str(count))]),
            "Result is not a receipt for the accepted request")
    require(read(manifest) == dict(version=1, runId=run["runId"], instanceId=run["source"]["id"],
                                   channelId=channel, requestSha256=sha(home / "request.json"),
                                   encoding="binary64-le", columns=read(data / "Fig5.json")["columns"],
                                   timeUnit="s", potentialUnit="1", frequencyHz=8000, ticks=count,
                                   bytes=count*72, traceSha256=sha(trace)) and trace.stat().st_size == count*72,
            "Invalid manifest or trace length")
    if prefix is not None:
        require(run["phase"] == "cancelled" and (808 <= count < 3200 if prefix else count == 0)
                and trace.read_bytes() == prefix[:count*72], "Cancellation lost or added a model step")
        report = dict(ticks=count, sha256=sha(trace))
    else:
        archive = zlib.decompress((data / "Fig5.dat").read_bytes()[4:])
        require(hashlib.sha256(archive).hexdigest() ==
                "a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e", "Fig5 archive changed")
        report = verify(trace.read_bytes(), archive, run["source"]["amplitude"])
    return dict(report, runId=run["runId"], initiatedBy=run["initiatedBy"], actor=run["actor"],
                receipt_sha256=sha(home / "receipt.json"), artifact_sha256=run["artifactSha256"])


def rejected(api, state, other):
    message = start(state)
    for field in ("Origin", "X-NeuroModeler"):
        api.post(message, omit=field, reject=403)
    for invalid in (dict(message, reset=False), dict(message, reset=1), dict(message, paused=True),
                    dict(message, amplitude="1"), dict(message, pid=int(state["pid"])),
                    {k: v for k, v in message.items() if k != "reset"},
                    dict(command("capture"), **{k: message[k] for k in (*ADDRESS, "channel", "amplitude")})):
        api.post(invalid, reject=400)
    api.post(dict(start(state), pid=other["pid"]), reject=503)
    api.conflict(dict(start(state), project=other["project"]), "project_changed")
    api.conflict(dict(start(state), channel=other["channels"][0]["channel"]), "channel_changed")
    api.conflict(dict(start(state), amplitude=1.25), "invalid_amplitude")
    api.conflict(dict(start(state), amplitude=0.25), "revision_conflict")
    for item in (state, other):
        require(current(api, item) is None and api.inspect(item["id"]) == item,
                "A rejected command changed a designer")


def active(api, state, run):
    for body in (dict(action="inspect", id=state["id"]), edit(state, 0.25),
                 operation(state, "save"), operation(state, "copy"), start(state)):
        api.conflict(body, "calculation_active")
    refused(api.session, request(state), "calculation_active")
    api.conflict(control(run, "applicationPause"), "invalid_transition")
    api.post(dict(control(run, "applicationCancel"), runId="0"), reject=400)
    api.conflict(dict(control(run, "applicationResume"), runId="2" if run["runId"] == "1" else "1"),
                 "run_changed")
    require(current(api, state) == run and api.session.api()["runs"] == [],
            "Rejected control advanced the live model or created a worker")


def wait_completed(api, state, initial):
    last_tick = initial["ticks"]

    def poll():
        nonlocal last_tick
        run = current(api, state)
        require(run["ticks"] >= last_tick and run["phase"] in ("running", "completed")
                and run.get("mode") == initial.get("mode") and run.get("stimuli") == initial.get("stimuli")
                and run["command"] == initial["command"] and run["actor"] == initial["actor"]
                and run["runId"] == initial["runId"] and run["source"] == initial["source"]
                and run["initiatedBy"] == initial["initiatedBy"], f"Wrong live generation: {run}")
        if run["phase"] == "completed":
            require(run["control"] != initial["control"], "Completion did not invalidate controls")
            return run
        require(run["control"] == initial["control"], "A tick invalidated a valid control")
        last_tick = run["ticks"]

    result = until(poll, 135)
    fresh = api.inspect(state["id"])
    verify_state(fresh, state["channels"][0]["amplitude"], state["dirty"], state)
    api.conflict(start(state), "revision_conflict")
    return result, fresh


def exercise(api, args, browser, original, other, roots, steps):
    session = api.session
    driver = api.known[original["id"]][0]
    data = args.portal.parent / "data"
    first, second = roots

    def evidence(number):
        return read(steps / f"{number:02}.json")

    def signal(name, ack):
        step(steps, driver, name, ack)
        return evidence(int(ack[:2]))["run"]

    def update(state, amplitude):
        if browser:
            body, reply = browser.edit(state, amplitude)
        else:
            body = edit(state, amplitude)
            reply = api.post(body)
        # Restoring the saved amplitude can also restore the saved signature.
        # Whatever the GUI reports must be identical in the next inspection.
        require(valid_uuid(body["command"]) and body == dict(edit(state, amplitude), command=body["command"])
                and type(reply.get("dirty")) is bool and (amplitude == 1. or reply["dirty"]),
                f"Invalid amplitude edit or dirty state: {reply}")
        new = api.inspect(state["id"])
        verify_state(new, amplitude, reply["dirty"], state)
        require(reply == dict(new, command=body["command"], replayed=False, applied=amplitude),
                "Edit receipt does not match the live designer")
        return new

    def submit(state):
        message = start(state)
        reply = api.post(message)
        return message, reply, checked(reply, state, message)

    def transition(run, action):
        message = control(run, action)
        reply = api.post(message)
        return message, reply, checked(reply, run["source"], message)

    rejected(api, original, other)
    (steps / "application.flag").touch(exist_ok=False)
    require(not signal("01-input", "01-open"), "Declined reset was committed")
    changed = update(original, 0.5)
    api.conflict(start(original), "revision_conflict")
    require(not signal("02-edited", "02-refused") and evidence(2)["errorCode"] == "revision_conflict"
            and all(not any(folder.iterdir()) for folder in roots), "Outdated preparation created a run")
    paused = signal("03-start", "03-paused")
    require(current(api, changed) == paused, "Portal missed the window launch or exit refusal")
    native = prepared(first, paused, changed, "window", args.driver)
    api.conflict(dict(start(changed), command=paused["command"]), "command_conflict")
    active(api, changed, paused)
    require(api.inspect(other["id"]) == other and current(api, other) is None, "Confused two designers")

    # A second, uninstrumented GUI owns its own model and storage. It can start
    # independently even when the first window is application-modal.
    second_start, ack, clean = submit(other)
    ordinary = prepared(second, clean, other, "browser", args.gui)
    require(clean["runId"] != paused["runId"] and read(second / "identity.json") != read(first / "identity.json"),
            "Shared record identity")
    require(api.post(second_start) == dict(ack, replayed=True), "Duplicate reset accepted twice")
    api.conflict(dict(second_start, amplitude=0.5), "command_conflict")
    api.conflict(dict(control(clean, "applicationCancel"), runId=paused["runId"]), "run_changed")
    require(current(api, other) == clean and current(api, changed) == paused, "Control crossed desktops")

    if browser:
        browser.observe(paused)
        resume, receipt = browser.resume(paused, lose_reply=True)
        pause, response = browser.pause(receipt["run"])
        running = checked(receipt, changed, resume)
        held = checked(response, changed, pause)
    else:
        resume, receipt, running = transition(paused, "applicationResume")
        until(lambda: current(api, changed)["ticks"] > 0, 15)
        _, _, held = transition(running, "applicationPause")
    advance(paused, running, "browser", "running")
    advance(running, held, "browser", "paused")
    require(0 < held["ticks"] < 3200 and api.post(resume) == dict(receipt, replayed=True),
            "Replaying an accepted resume lost the original boundary")
    api.conflict(control(paused, "applicationResume"), "run_changed")
    require(current(api, changed) == held, "An old resume advanced a later pause")
    if browser:
        browser.observe(held)
    else:
        stop(session.manager)
        session.api(status=503)
        session.start_manager()
        api.online()
        require(current(api, changed) == held and current(api, other) == clean
                and api.post(resume) == dict(receipt, replayed=True), "Restart lost a live receipt")

    _, _, clean_running = transition(clean, "applicationResume")
    advance(clean, clean_running, "browser", "running")
    resumed = signal("04-resume", "05-running")
    require(evidence(4)["run"] == held, "Qt missed the web pause")
    advance(held, resumed, "window", "running")
    completed, fresh = wait_completed(api, changed, resumed)
    until(lambda: (steps / "06-completed").is_file(), 10)
    require(evidence(6)["run"] == completed, "Qt and portal disagree about the final run")
    if browser:
        browser.result(completed)
    reference, unmodified = wait_completed(api, other, clean_running)
    edited = finished(first, completed, native, data)
    original_result = finished(second, reference, ordinary, data)
    require(api.post(second_start) == dict(ack, replayed=True) and current(api, other) == reference,
            "Replaying a finished start reset the second model")
    before = snapshot(first, second)

    # Reverse the direction. The browser requests a new reset and Qt pauses
    # after one pulse. Compare the cancelled prefix to the other live GUI.
    restored = update(fresh, 1.0)
    if browser:
        body, response = browser.start(restored, lose_reply=True)
        latest = checked(response, restored, body)
        browser.observe(latest)
    else:
        body, response, latest = submit(restored)
    partial_input = prepared(first, latest, restored, "browser", args.driver)
    require(latest["runId"] != completed["runId"], "Reused an old run")
    api.conflict(control(completed, "applicationCancel"), "run_changed")
    require(current(api, restored) == latest, "An old control cancelled the new run")
    partial = signal("07-continue", "08-kept")
    require(evidence(7)["run"] == latest and current(api, restored) == partial
            and not (first / latest["runId"] / "receipt.json").exists(), "Declined cancellation took effect")
    advance(latest, partial, "window", "paused")
    if browser:
        browser.observe(partial)
        cancel, response = browser.cancel(partial)
        ended = checked(response, restored, cancel)
        browser.observe(ended)
    else:
        cancel, response, ended = transition(partial, "applicationCancel")
    advance(partial, ended, "browser", "cancelled")
    require(signal("09-cancelled", "09-complete") == ended and ended["ticks"] == partial["ticks"]
            and api.post(cancel) == dict(response, replayed=True) and current(api, restored) == ended,
            "Wrong cancellation acknowledgement")
    trace = second / reference["runId"] / "output/trace.bin"
    cancelled = finished(first, ended, partial_input, data, trace.read_bytes())
    exit_state = api.inspect(restored["id"])
    verify_state(exit_state, 1., False, restored)
    require(api.inspect(other["id"]) == unmodified and current(api, other) == reference,
            "Cancellation changed the independent designer")
    require(before.items() <= snapshot(first, second).items(), "New run overwrote an older artifact")
    api.online()

    # This one must exit on its own. The usual driver step() helper treats
    # process termination as a failure, even for an intentional clean exit.
    before_exit = snapshot(first, second)
    if browser:
        body, response = browser.start(exit_state)
        exiting = checked(response, exit_state, body)
        browser.observe(exiting)
        browser.check()
    else:
        _, _, exiting = submit(exit_state)
    bound = prepared(first, exiting, exit_state, "browser", args.driver)
    require(current(api, exit_state) == exiting, "Final reset did not stay paused at tick zero")
    (steps / "10-exit").touch(exist_ok=False)
    code = driver.wait(timeout=35)
    events = (steps / "live.txt").read_text(encoding="utf-8").splitlines()
    require(code == 0 and events[-1:] == ["OK PASS"],
            f"Designer did not exit normally: {code}, last steps {events[-5:]}")
    require(evidence(10)["run"] == exiting, "Qt confirmed exit for another run")
    final = read(steps / "exit.json")["run"]
    advance(exiting, final, "window", "cancelled")
    exit_result = finished(first, final, bound, data, b"")
    require(before_exit.items() <= snapshot(first, second).items(), "Exit rewrote a previous result")
    until(lambda: not (session.home.parent / "instances" / (exit_state["id"] + ".lock")).exists(), 10)
    require(api.known[other["id"]][0].poll() is None and api.inspect(other["id"]) == unmodified
            and current(api, other) == reference and session.api()["runs"] == [],
            "Exit affected the other designer or created a background job")
    for folder, runs in ((first, (completed, ended, final)), (second, (reference,))):
        require({p.name for p in folder.iterdir()} == {"identity.json", *(r["runId"] for r in runs)},
                "Duplicate or missing application directory")
    return dict(edited=edited, original=original_result, cancelled=cancelled, exit=exit_result)


def captures(steps, out, roots, schedule=False):
    log = steps / "live.txt"
    events = log.read_text(encoding="utf-8").splitlines()
    require(events[-1:] == ["OK PASS"] and all(line.startswith("OK ") for line in events),
            "Incomplete Qt evidence")
    images = []
    for i in (range(11, 17) if schedule else range(1, 11)):
        image = steps / f"{i:02}.png"
        require(image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"), f"Invalid capture {image.name}")
        images.append(sha(image))
        if out:
            for path in (image, image.with_suffix(".json")):
                shutil.copyfile(path, out / ("qt-" + path.name))
    require(len(set(images)) == len(images), "Indistinguishable Qt states, verify offscreen fonts")
    if out:
        shutil.copyfile(log, out / log.name)
        if not schedule:
            shutil.copyfile(steps / "exit.json", out / "qt-exit.json")
        for i, folder in enumerate(roots, 1):
            shutil.copytree(folder, out / f"desktop-{i:02}")
    return len(events)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("portal", "dispatcher", "console", "gui", "driver", "project")
    for name in paths:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"))
    parser.add_argument("--schedule", action="store_true", help="Drive the interactive Fig5 schedule in Designer")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    for name in paths:
        setattr(args, name, getattr(args, name).resolve(strict=True))
    require(not args.driver.samefile(args.gui), "Separate Qt driver and regular GUI required")
    files = fig5(args.project)
    with DesktopTemp(prefix="nm-a-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances, copies = base / "instances", base / "copies"
        for path in (instances, copies, base / "ipc"):
            path.mkdir(mode=0o700)
        session = Session(base, args.portal, args.dispatcher, args.console, args.project)
        session.env = environment(base, instances)
        session.env["NMSDK_PORTAL_COPIES"] = str(copies)
        stack.callback(session.close)
        known = {}
        roots = [base / f"desktop-{i:02}" / "ApplicationRuns" for i in (1, 2)]
        language = "en" if args.browser == "firefox" else "ru"
        first = launch(stack, args.driver, instances, files, known, live=True, copies=copies,
                       application_runs=roots[0], language=language)
        second = launch(stack, args.gui, instances, files, known, copies=copies,
                        application_runs=roots[1], language=language)
        session.start_manager()
        session.start_web()
        api = Designer(session, known)
        api.online()
        original, other = api.inspect(first), api.inspect(second)
        for state in (original, other):
            verify_state(state, 1, False)
        require(all(original[k] != other[k] for k in ADDRESS) and
                original["channels"][0]["channel"] != other["channels"][0]["channel"], "Shared address")
        before = project_files(base, files)
        steps = base / "desktop-01/steps"
        browser = None
        if args.browser:
            from application_browser import ApplicationBrowser
            browser = ApplicationBrowser(stack, args, session)
        elif args.out:
            args.out.mkdir(parents=True, exist_ok=False)
        if args.schedule:
            from application_interactive import exercise as drive
        else:
            drive = exercise
        report = drive(api, args, browser, original, other, roots, steps)
        report["qt_checks"] = captures(steps, args.out, roots, args.schedule)
        require(project_files(base, files) == before and not any(copies.iterdir()),
                "Application run modified an open project or saved a copy")
        require({p.name: sha(p) for p in session.project.iterdir()} == session.before
                and not any((session.home / "runs").glob("*")), "Unexpected dispatcher project or worker")
    require(fig5(args.project) == files, "Original project changed")
    checks = ["two private GUI processes", "explicit reset", "stale window refused", "window start at zero",
              "close declined", "exit declined with hidden designer", "active project protected",
              "independent second start", "control isolation",
              "receipt replay", "command conflict", "portal pause", "stale resume refused", "window resume",
              "two completed traces", "clean archive agreement", "independent half-amplitude response",
              "portal start", "automatic dialog", "window pause", "declined cancellation", "portal cancellation",
              "exact cancelled prefix", "immutable artifacts", "no implicit save", "empty queue",
              "confirmed hidden exit", "zero-tick cancellation receipt", "second GUI survived"]
    checks += ["browser lost reply", "lost start recovered after reload"] if args.browser else ["dispatcher restart"]
    if args.schedule:
        checks = ["two private GUI processes", "window interactive reset", "Qt and portal schedule",
                  "receipt replay", "stale control refused", "command conflict", "portal resume",
                  "four verified writes", "nine columns match standalone worker", "initial amplitude restored",
                  "portal interactive reset", "declined and confirmed Qt cancellation", "unsaved edit preserved",
                  "first archive unchanged", "independent second window", "empty queue",
                  "lost independent approval stopped before acknowledgement"]
        if args.browser:
            checks.append("lost stimulus reply")
    print(json.dumps(dict(report, status="passed", checks=checks, browser=args.browser, language=language,
                          gui_sha256=sha(args.gui), driver_sha256=sha(args.driver)), indent=2))


if __name__ == "__main__":
    main()
