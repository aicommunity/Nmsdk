"""Verify in-process Designer replays with real Qt controls, HTTP and isolated application archives."""
import argparse
from contextlib import ExitStack
import http.client
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit

from application_interactive import added, approved, archive, stimulus
from application_run import advance, checked, control, current, finished, prepared, start, wait_completed
from background_designer import ADDRESS, source, source_id
from designer_integration import Designer, edit, project_files, verify_state
from desktop_integration import DesktopTemp, environment, fig5, launch
from dispatch_integration import Session, read, require, sha, until
from live_designer import step
from save_designer import snapshot
import worker_interactive as worker
from worker_replay import alter_signal


def selection(state, primary):
    return dict(start(state, "mode" in primary), replayOf=primary["runId"],
                originalReceiptSha256=primary["receiptSha256"])


def lost_start(api, state, body):
    """Observe the committed command through an independent read, never read its HTTP response."""
    address = urlsplit(api.session.url)
    connection = http.client.HTTPConnection(address.hostname, address.port, timeout=10)
    try:
        connection.request("POST", "/api/designer", json.dumps(body).encode(),
                           {"Origin": api.session.url.rstrip("/"), "X-NeuroModeler": "portal",
                            "Content-Type": "application/json"})

        def committed():
            run = current(api, state)
            if run and run["command"] == body["command"]:
                return run

        paused = until(committed, 15)
    finally:
        connection.close()
    # The retry must acknowledge the original boundary even if it is now past.
    retry = api.post(body)
    worker.same("recovered start", paused, retry["run"])
    require(retry.get("replayed") is True, "Retry created another run")
    checked(dict(retry, replayed=False), state, body)
    api.conflict(dict(body, originalReceiptSha256="0" * 64), "command_conflict")
    require(current(api, state) == paused, "Retry or UUID conflict changed the recovered run")
    return paused, retry


def linked(primary, run, comparison):
    require(run["runId"] != primary["runId"] and run["replayOf"] == primary["runId"] and
            run["originalReceiptSha256"] == primary["receiptSha256"] and run["comparison"] == comparison and
            (bool(run["firstDifference"]) == (comparison == "different")) and
            ("receiptSha256" in run) == (run["phase"] == "completed") and
            run.get("mode") == primary.get("mode"), f"Replay lost its primary or comparison: {run}")
    worker.same("original stimulus UUIDs and authors", primary.get("stimuli"), run.get("stimuli"))


def replay_plan(run):
    # Independent order, repeated value and previous levels, not a reconstruction
    # from the replay's schedule or its own receipt.
    if "mode" not in run:
        return [], []
    plan, changes = worker.events(run["runId"])
    for rows in (plan, changes):
        for i, row in enumerate(rows, 1):
            row.update(actor="replay", commandId=str(i), channelId=source_id(run["source"]["channel"]))
    return plan, changes


def exact(path, expected):
    worker.same(str(path), expected, read(path))
    worker.same(path.name + " bytes", worker.compact(expected), path.read_bytes())


def pending(root, state, primary, run, actor):
    linked(primary, run, "pending")
    require(run["phase"] == "paused" and run["ticks"] == 0 and run["actor"] == run["initiatedBy"] == actor,
            "Replay was not prepared at zero by the selected client")
    expected = source(dict(start(state), command=run["command"]), state["dirty"])
    worker.same("live address", dict(expected, modelSha256=primary["source"]["modelSha256"]), run["source"])
    require(run["source"]["revision"] != primary["source"]["revision"], "Archived control revision reused")
    old, home = root / primary["runId"], root / run["runId"]
    require(not any((home / n).exists() for n in ("approved.json", "receipt.json", "binding.json", "output")),
            "Premature result or editable approvals")
    request = read(old / "request.json")
    request["run"].update(runId=home.name, instanceId=state["id"], initiatedBy=actor, replayOf=old.name)
    exact(home / "request.json", request)
    for name in ("inputs.json", "snapshot/Model_00.xml", "snapshot/Parameters_00.xml"):
        worker.same(name, sha(old / name), sha(home / name))
    plan, _ = replay_plan(run)
    exact(home / "approval.json", dict(version=1, runId=home.name, replayOf=old.name, instanceId=state["id"],
          requestSha256=sha(home / "request.json"), originalReceiptSha256=sha(old / "receipt.json"),
          originalBindingSha256=sha(old / "binding.json"), scheduleSha256=worker.sha(worker.compact(plan))))
    return snapshot(old, home)


def result(root, primary, run, frozen, *, pristine=None):
    """Rebuild the complete replay receipt and compare all nine fields without trusting matches."""
    old, home = root / primary["runId"], root / run["runId"]
    require(frozen.items() <= snapshot(old, home).items(), "Inputs changed after accepting a replay")
    output = home / "output"
    data = (output / "trace.bin").read_bytes()
    count = run["ticks"]
    signal = worker.inspect_trace(data, count, "mode" in run)
    reference = (old / "output/trace.bin").read_bytes()[:len(data)]
    first = worker.difference(reference, data)
    completed = run["phase"] == "completed"
    comparison = "match" if completed else "unavailable"
    if pristine is None:
        worker.same("all nine columns, including a cancelled prefix", worker.sha(reference), worker.sha(data))
        worker.same("first differing sample", None, first)
    else:
        comparison = "different"
        require(completed and data == pristine and first and first["tick"] == 123 and
                first["column"] == "CSNM.Output[2]", f"Unexpected independent discrepancy: {first}")
        explanation = re.fullmatch(r"CSNM\.Output\[2\] at tick 123: expected ([^,]+), observed (.+)",
                                   run["firstDifference"])
        require(explanation and float(explanation[1]) == first["reference"] and
                float(explanation[2]) == first["actual"], "Wrong diagnostic for first differing sample")
    linked(primary, run, comparison)
    plan, changes = replay_plan(run)
    changes = [c for c in changes if int(c["completedTicks"]) < count]
    worker.same("number of replayed changes", len(changes), run.get("applied", 0))
    exact(output / "schedule.json", plan)
    request = read(home / "request.json")
    journal = dict(request, changes=changes, changeCount=str(len(changes)))
    channel = request["channels"][0]["channelId"]
    manifest = dict(version=3, runId=home.name, instanceId=run["source"]["id"], channelId=channel,
                    requestSha256=sha(home / "request.json"), approvalSha256=sha(home / "approval.json"),
                    scheduleSha256=sha(output / "schedule.json"), journalSha256=worker.sha(worker.compact(journal)),
                    diagnosticSha256=worker.sha(b""), outcome=run["phase"], matches=comparison == "match",
                    firstDifference=run["firstDifference"], encoding="binary64-le", columns=worker.COLUMNS,
                    timeUnit="s", potentialUnit="1", frequencyHz=8000, ticks=count, bytes=len(data),
                    traceSha256=worker.sha(data))
    exact(output / "manifest.json", manifest)
    worker.same("published artifact", sha(output / "manifest.json"), run["artifactSha256"])
    receipt = dict(journal, result=dict(runId=home.name, outcome=run["phase"],
                   artifactSha256=run["artifactSha256"], channels=[dict(channelId=channel, completedTicks=str(count))]))
    exact(home / "receipt.json", receipt)
    digest = sha(home / "receipt.json")
    if completed:
        worker.same("published receipt", digest, run["receiptSha256"])
    exact(home / "binding.json", dict(version=1, runId=home.name, approvalSha256=manifest["approvalSha256"],
                                     receiptSha256=digest))
    return dict(runId=home.name, replayOf=old.name, initiatedBy=run["initiatedBy"], actor=run["actor"],
                phase=run["phase"], comparison=comparison, firstDifference=first, diagnostic=run["firstDifference"],
                ticks=count, changes=changes, traceSha256=manifest["traceSha256"], signalSha256=signal,
                receiptSha256=digest, artifactSha256=run["artifactSha256"], bindingSha256=sha(home / "binding.json"),
                approvalSha256=manifest["approvalSha256"], originalReceiptSha256=run["originalReceiptSha256"])


def resume(api, paused):
    message = control(paused, "applicationResume")
    running = checked(api.post(message), paused["source"], message)
    advance(paused, running, "browser", "running")
    return running


def primary_run(api, args, state, root, exe, steps=None):
    interactive = steps is not None
    body = start(state, interactive)
    run = checked(api.post(body), state, body)
    binding = prepared(root, run, state, "browser", exe, interactive)
    if interactive:
        driver = api.known[state["id"]][0]
        for actor, tick, amplitude, signal in [("window", 800, .25, "25-first"), ("browser", 800, .75, ""),
                                                ("browser", 801, .5, ""), ("window", 802, .5, "25-last")]:
            if signal:
                step(steps, driver, signal, signal + "-added")
                after = current(api, state)
                worker.same(signal, dict(run=after, errorCode=""), read(steps / (signal + ".json")))
            else:
                change = stimulus(run, tick, amplitude)
                after = checked(api.post(change), state, change)
            added(run, after, actor, tick, amplitude)
            approved(root, after)
            run = after
    completed, fresh = wait_completed(api, state, resume(api, run))
    check = archive(root, completed, binding) if interactive else finished(root, completed, binding,
                                                                          args.portal.parent / "data")
    worker.same("primary receipt", sha(root / completed["runId"] / "receipt.json"), completed["receiptSha256"])
    return completed, fresh, check

def exercise(api, args, state, other, roots, steps):
    root, second = roots
    driver = api.known[state["id"]][0]
    report = {}

    def evidence(label):
        info = read(steps / f"{label}.json")
        require(info["errorCode"] == "", f"Unexpected Qt error at {label}: {info}")
        return info["run"]

    def immutable():
        require(current(api, other) is None and api.inspect(other["id"]) == other and not any(second.iterdir())
                and api.session.api()["runs"] == [], "Replay reached a second application or the queue")

    def read_only(paused):
        api.conflict(stimulus(paused, 1000, .125), "replay_read_only")
        require(current(api, state) == paused, "Denied stimulus changed a replay")

    (steps / "application.flag").touch(exist_ok=False)
    (steps / "replay.flag").touch(exist_ok=False)
    step(steps, driver, "01-input", "20-open")
    untouched = {}
    for number, name in ((21, "fixed"), (25, "interactive")):
        interactive = name == "interactive"
        original, state, details = primary_run(api, args, state, root, args.driver, steps if interactive else None)
        row = report[name] = dict(primary=details, receiptSha256=original["receiptSha256"])
        immutable()
        primary_files = snapshot(root / original["runId"])
        # The driver declines the first confirmation, then selects the same
        # reference via the visible Replay button after an explicit refresh.
        step(steps, driver, f"{number}-source", f"{number+1}-paused")
        worker.same("Qt primary", original, evidence(number))
        paused = current(api, state)
        worker.same("Qt replay start", paused, evidence(number+1))
        frozen = pending(root, state, original, paused, "window")
        if not interactive:
            # Even after the last 128 replies have displaced the start receipt,
            # its UUID cannot be reassigned to a different request for this run.
            for _ in range(128):
                api.conflict(edit(state, .125), "calculation_active")
            api.conflict(dict(control(paused, "applicationCancel"), command=paused["command"]), "command_conflict")
            require(current(api, state) == paused, "Reusing the evicted start UUID cancelled a fixed replay")
            row["eviction"] = dict(refusals=128, action="applicationCancel",
                                  command=paused["command"], error="command_conflict")
        read_only(paused)
        running = resume(api, paused)
        linked(original, running, "pending")
        actual, state = wait_completed(api, state, running)
        step(steps, driver, f"{number+2}-observe", f"{number+2}-checked")
        worker.same("Qt observed HTTP resume", actual, evidence(number+2))
        row["window"] = result(root, original, actual, frozen)
        require(snapshot(root / original["runId"]) == primary_files, "Qt replay rewrote its primary archive")

        # The original is no longer the latest visible result. Resolve it by
        # its explicit ID and receipt. Lose the reply in both execution modes.
        previous = snapshot(root)
        message = selection(state, original)
        paused, retry = lost_start(api, state, message)
        frozen = pending(root, state, original, paused, "browser")
        api.conflict(control(actual, "applicationCancel"), "run_changed")
        read_only(paused)
        step(steps, driver, f"{number+3}-resume", f"{number+3}-running")
        running = evidence(f"{number+3}-running")
        advance(paused, running, "window", "running")
        linked(original, running, "pending")
        completed, state = wait_completed(api, state, running)
        step(steps, driver, f"{number+3}-observe", f"{number+3}-checked")
        worker.same("Qt resumed HTTP replay", completed, evidence(number+3))
        worker.same("retry after completion", retry, api.post(message))
        worker.same("retry did not reset the model", completed, current(api, state))
        row["browser"] = result(root, original, completed, frozen)
        row["recoveredCommand"] = message["command"]
        require(previous.items() <= snapshot(root).items() and untouched.items() <= snapshot(root).items(),
                "New replay overwrote an older artifact")
        untouched = snapshot(root)
        immutable()

    body = selection(state, original)
    paused = checked(api.post(body), state, body)
    frozen = pending(root, state, original, paused, "browser")
    # Reaching the first pulse can take longer than the ordinary click timeout.
    def cancelled():
        require(driver.poll() is None, "Qt driver exited during the partial replay")
        return (steps / "29-finished").exists()

    (steps / "29-cancel").touch(exist_ok=False)
    until(cancelled, 80)
    boundary = evidence("29-partial")
    ended = current(api, state)
    worker.same("Qt replay cancellation", ended, evidence(29))
    require(boundary["phase"] == "paused" and boundary["ticks"] == ended["ticks"] and
            808 <= ended["ticks"] < 3200, "Cancellation lost or added steps")
    linked(original, boundary, "pending")
    advance(boundary, ended, "window", "cancelled")
    report["cancelled"] = result(root, original, ended, frozen)
    require(untouched.items() <= snapshot(root).items(), "Cancellation changed an earlier archive")
    verify_state(api.inspect(state["id"]), 1, False, state)
    ids = {report[mode][kind]["runId"] for mode in ("fixed", "interactive")
           for kind in ("primary", "window", "browser")}
    require(len(ids) == 6 and ended["runId"] not in ids and
            {p.name for p in root.iterdir()} == ids | {"identity.json", ended["runId"]},
            "Unexpected or missing replay directory")
    immutable()
    protected = snapshot(root)
    report["negative"] = negative(api, args, other, second)
    require(snapshot(root) == protected and current(api, state) == ended and api.session.api()["runs"] == [],
            "Second desktop changed the first or created a worker")
    return report


def negative(api, args, state, root):
    """Only alter the disposable, second GUI's private fixture. Retain both versions."""
    original, state, details = primary_run(api, args, state, root, args.gui)
    home = root / original["runId"]
    before = root.parent.parent / "desktop-02-pristine"
    shutil.copytree(root, before)
    pristine = (before / home.name / "output/trace.bin").read_bytes()
    checks = []

    def refuse(label, reason, **patch):
        inspected = api.inspect(state["id"])
        files = snapshot(root)
        api.conflict(dict(selection(inspected, original), **patch), reason)
        require(files == snapshot(root) and current(api, state) == original,
                "Refused replay affected the current result or archive")
        checks.append(dict(case=label, error=reason))

    for partial in (dict(replayOf=home.name), dict(originalReceiptSha256=original["receiptSha256"])):
        api.post(dict(start(state), **partial), reject=400)
    refuse("wrongReceipt", "replay_changed", originalReceiptSha256="0" * 64)
    refuse("wrongMode", "replay_changed", mode="interactive")
    trace = home / "output/trace.bin"
    try:
        trace.write_bytes(bytes([pristine[0] ^ 1]) + pristine[1:])
        refuse("damagedArchive", "replay_unavailable")
    finally:
        trace.write_bytes(pristine)
    require(all(sha(home / p.relative_to(before / home.name)) == sha(p)
                for p in (before / home.name).rglob("*") if p.is_file()), "Corruption fixture not restored")

    # The independent reference differs at exactly one potential sample.
    # Rebuild its entire binding, so the engine must really calculate and compare.
    alter_signal(home)
    anchor = home / "binding.json"
    changed = sha(home / "receipt.json")
    anchor.write_bytes(worker.compact(dict(read(anchor), receiptSha256=changed)))
    reference = dict(original, receiptSha256=changed, artifactSha256=sha(home / "output/manifest.json"))
    require(changed != original["receiptSha256"], "Negative control did not change the receipt")
    state = api.inspect(state["id"])
    body = selection(state, reference)
    ready = checked(api.post(body), state, body)
    frozen = pending(root, state, reference, ready, "browser")
    completed, state = wait_completed(api, state, resume(api, ready))
    different = result(root, reference, completed, frozen, pristine=pristine)
    require({p.name for p in root.iterdir()} == {"identity.json", home.name, completed["runId"]},
            "Refused command created a run")
    primary = snapshot(root)
    api.conflict(selection(state, completed), "replay_unavailable")
    state = api.inspect(state["id"])
    change = edit(state, .5)
    edited = api.accepted(state, change, api.post(change))
    api.conflict(selection(edited, reference), "replay_changed")
    verify_state(api.inspect(edited["id"]), .5, True)
    require(snapshot(root) == primary and current(api, state) == completed,
            "Changing a live parameter rewrote the comparison")
    checks.extend([dict(case="replayOfReplay", error="replay_unavailable"),
                   dict(case="changedAmplitude", error="replay_changed")])
    return dict(primary=details, refusals=checks, different=different, pristine="desktop-02-pristine",
                altered="desktop-02", originalReceiptSha256=original["receiptSha256"],
                alteredReceiptSha256=changed)

def save_evidence(base, roots, steps, out):
    if not out:
        return
    for log in steps.glob("live.txt"):
        shutil.copyfile(log, out / log.name)
    for pattern in ("2*.png", "2*.json"):
        for path in steps.glob(pattern):
            shutil.copyfile(path, out / ("qt-" + path.name))
    for folder, name in [(roots[0], "desktop-01"), (roots[1], "desktop-02"),
                         (base / "desktop-02-pristine", "desktop-02-pristine")]:
        if folder.is_dir():
            shutil.copytree(folder, out / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("portal", "dispatcher", "console", "gui", "driver", "project")
    for name in paths:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    for name in paths:
        setattr(args, name, getattr(args, name).resolve(strict=True))
    require(not args.driver.samefile(args.gui), "Separate Qt driver and regular GUI required")
    files = fig5(args.project)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    with DesktopTemp(prefix="nm-r-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances, copies = base / "instances", base / "copies"
        for path in (instances, copies, base / "ipc"):
            path.mkdir(mode=0o700)
        roots = [base / f"desktop-{i:02}" / "ApplicationRuns" for i in (1, 2)]
        steps = base / "desktop-01/steps"
        # Also retain the evidence on an assertion failure, after our own
        # processes exit and before the private fixture is removed.
        stack.callback(save_evidence, base, roots, steps, args.out)
        session = Session(base, args.portal, args.dispatcher, args.console, args.project)
        session.env = environment(base, instances)
        session.env["NMSDK_PORTAL_COPIES"] = str(copies)
        stack.callback(session.close)
        known = {}
        first = launch(stack, args.driver, instances, files, known, live=True, copies=copies,
                       application_runs=roots[0], language="ru")
        second = launch(stack, args.gui, instances, files, known, copies=copies,
                        application_runs=roots[1], language="ru")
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
        report = exercise(api, args, original, other, roots, steps)
        require(project_files(base, files) == before and not any(copies.iterdir()),
                "Replay modified an open project or saved a copy")
        require({p.name: sha(p) for p in session.project.iterdir()} == session.before
                and not any((session.home / "runs").glob("*")), "Unexpected dispatcher project or worker")
        lines = (steps / "live.txt").read_text(encoding="utf-8").splitlines()
        require(lines[-1:] == ["OK PASS"] and all(line.startswith("OK ") for line in lines), "Qt checks missing")
        shots = [steps / f"{n}.png" for n in range(21, 30)]
        require(all(p.read_bytes().startswith(b"\x89PNG\r\n\x1a\n") for p in shots) and
                len({sha(p) for p in shots}) == len(shots), "Missing or indistinguishable Qt evidence")
    require(fig5(args.project) == files, "Original project changed")
    checks = ["two private GUI processes", "fixed primary", "mixed-author interactive primary",
              "Qt refresh and declined confirmation", "Qt replay and HTTP resume", "HTTP replay and Qt resume",
              "lost HTTP acknowledgement recovered by UUID", "same request before and after completion",
              "UUID collision refused", "stale control refused", "read-only replay schedule", "original UUIDs",
              "reconstructed approvals and journals", "binary equality of all nine fields", "partial cancellation",
              "receipt mismatch", "mode mismatch", "amplitude mismatch", "damaged archive", "replay of replay",
              "independent first difference", "unchanged open projects", "empty queue"]
    report.update(status="passed", checks=checks, qt_checks=len(lines), language="ru", browser=None,
                  driver_sha256=sha(args.driver), gui_sha256=sha(args.gui))
    text = json.dumps(report, indent=2)
    if args.out:
        (args.out / "application-replay.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
