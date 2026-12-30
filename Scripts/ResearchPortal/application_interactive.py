"""Interactive branch of application_run.py. Use --schedule to exercise both clients."""
import math

from application_run import active, advance, checked, control, current, prepared, start, wait_completed
from background_designer import source_id
from designer_integration import edit, valid_uuid, verify_state
from dispatch_integration import read, require, sha, until
from live_designer import step
from save_designer import snapshot
from schedule_delivery import TRACE
import worker_interactive as worker


def stimulus(run, tick, amplitude):
    return dict(control(run, "applicationStimulate"), tick=tick, amplitude=amplitude)


def added(before, after, actor, tick, amplitude):
    advance(before, after, actor, "paused")
    event = dict(command=after["command"], actor=actor, tick=tick, amplitude=amplitude)
    worker.same("accepted stimuli", before["stimuli"] + [event], after["stimuli"])
    require(after["ticks"] == after["applied"] == 0, "A scheduled change advanced the paused model")


def archive(root, run, binding):
    require(all(sha(path) == digest for path, digest in binding.items()), "Frozen Designer inputs changed")
    key, source = run["runId"], run["source"]
    home = root / key
    channel = source_id(source["channel"])
    identity = dict(version=1, runId=key, channelId=channel, instanceId=source["id"])
    # Derive the expected order, actors, values and previous values independently
    # of schedule.json and the receipt. HTTP UUIDs are not journal ordinals.
    commands, changes = worker.events(key)
    for i, actor in enumerate(("window", "browser", "browser", "window"), 1):
        for rows in (commands, changes):
            rows[i-1].update(actor=actor, commandId=str(i), channelId=channel)
    if run["phase"] == "cancelled":
        commands, changes = [dict(commands[0], actor="browser")], []
    require(len(commands) == len(run["stimuli"]) and len(changes) == run["applied"],
            "The live journal and expected schedule disagree")
    report = dict(runId=key, initiatedBy=run["initiatedBy"], actor=run["actor"], stimuli=run["stimuli"],
                  applied=run["applied"], receiptSha256=sha(home / "receipt.json"))
    worker.verify(home, identity, read(home / "request.json"), run["phase"], commands, changes, report)
    require(report["artifactSha256"] == run["artifactSha256"] and int(report["ticks"]) == run["ticks"]
            and (not changes or report["traceSha256"] == TRACE), "Unexpected live artifact or Fig5 trace")
    return report


def exercise(api, args, browser, original, other, roots, steps):
    first, second = roots
    driver = api.known[original["id"]][0]

    def evidence(number):
        info = read(steps / f"{number}.json")
        observed = current(api, original)
        worker.same("Qt vs HTTP", dict(run=observed, errorCode=""), info)
        return observed

    def independent():
        require(api.inspect(other["id"]) == other and current(api, other) is None and not any(second.iterdir())
                and api.session.api()["runs"] == [], "Touched another GUI or the background queue")

    def send(run, tick, value, lose_reply=False):
        expected = stimulus(run, tick, value)
        if browser:
            body, reply = browser.stimulate(run, tick, value, lose_reply=lose_reply)
        else:
            body, reply = expected, api.post(expected)
        require(valid_uuid(body["command"]) and body == dict(expected, command=body["command"]),
                "Unexpected stimulus request")
        updated = checked(reply, run["source"], body)
        added(run, updated, "browser", tick, value)
        require(api.post(body) == dict(reply, replayed=True), "Duplicate lost its original receipt")
        api.conflict(dict(body, amplitude=math.nextafter(value, 1.)), "command_conflict")
        api.conflict(stimulus(run, tick, value), "run_changed")
        require(current(api, original) == updated, "Replayed or stale stimulus changed the run")
        if browser:
            browser.observe(updated)
        return updated, body, reply

    api.post(dict(start(original), mode="fixed"), reject=400)
    (steps / "application.flag").touch(exist_ok=False)
    (steps / "schedule.flag").touch(exist_ok=False)
    step(steps, driver, "01-input", "11-launched")
    launched = evidence(11)
    binding = prepared(first, launched, original, "window", args.driver, interactive=True)
    active(api, original, launched)
    independent()
    for patch in (dict(tick=-1), dict(tick=3200), dict(tick=.5), dict(amplitude="0.5"),
                  dict(amplitude=True), dict(amplitude=1.1), dict(parameter="Delay")):
        api.post(dict(stimulus(launched, 800, .25), **patch), reject=400)
    require(current(api, original) == launched, "Malformed requests altered the run")
    step(steps, driver, "12-add", "12-added")
    one = evidence(12)
    added(launched, one, "window", 800, .25)
    api.conflict(dict(stimulus(launched, 800, .25), command=one["command"]), "command_conflict")
    api.conflict(control(launched, "applicationResume"), "run_changed")
    if browser:
        browser.observe(one)
    two, old, response = send(one, 800, .75, lose_reply=True)
    three, _, _ = send(two, 801, .5)
    step(steps, driver, "13-add", "13-added")
    four = evidence(13)
    added(three, four, "window", 802, .5)
    require(api.post(old) == dict(response, replayed=True) and current(api, original) == four,
            "Old receipt replaced the current paused journal")
    if browser:
        browser.observe(four)
        resume, receipt = browser.resume(four)
    else:
        resume = control(four, "applicationResume")
        receipt = api.post(resume)
    running = checked(receipt, original, resume)
    advance(four, running, "browser", "running")
    require(running["stimuli"] == four["stimuli"] and running["ticks"] == 0, "Resume changed the journal")
    completed, fresh = wait_completed(api, original, running)
    until(lambda: (steps / "14-completed").is_file(), 10)
    require(evidence(14) == completed and completed["applied"] == 4, "Missing completed Qt observation")
    if browser:
        browser.result(completed)
    result = archive(first, completed, binding)
    intact = snapshot(first)
    independent()

    # Reverse the direction on a real unsaved edit. This run must neither
    # inherit the previous commands nor apply the pending write on cancellation.
    if browser:
        body, edited = browser.edit(fresh, .5)
    else:
        body = edit(fresh, .5)
        edited = api.post(body)
    changed = api.accepted(fresh, body, edited)
    if browser:
        body, reply = browser.start(changed, interactive=True)
    else:
        body = start(changed, interactive=True)
        reply = api.post(body)
    second_run = checked(reply, changed, body)
    new_binding = prepared(first, second_run, changed, "browser", args.driver, interactive=True)
    require(second_run["runId"] != completed["runId"] and api.post(body) == dict(reply, replayed=True),
            "Second start reused an old run or its replay created a new one")
    api.conflict(dict(start(changed), command=body["command"]), "command_conflict")
    api.conflict(stimulus(four, 801, .5), "run_changed")
    require(current(api, changed) == second_run, "A previous run changed the new experiment")
    if browser:
        browser.observe(second_run)
    queued, last, accepted = send(second_run, 800, .25)
    step(steps, driver, "15-review", "15-kept")
    require(evidence(15) == queued and not (first / queued["runId"] / "receipt.json").exists(),
            "Declining cancellation lost the pending change or published a result")
    step(steps, driver, "16-cancel", "16-finished")
    ended = evidence(16)
    advance(queued, ended, "window", "cancelled")
    require(ended["ticks"] == 0 and ended["stimuli"] == queued["stimuli"] and
            api.post(last) == dict(accepted, replayed=True) and current(api, changed) == ended,
            "Cancellation or replay wrongly applied a pending command")
    if browser:
        browser.observe(ended)
        browser.check()
    cancelled = archive(first, ended, new_binding)
    verify_state(api.inspect(original["id"]), .5, True, changed)
    require(intact.items() <= snapshot(first).items() and
            {p.name for p in first.iterdir()} == {"identity.json", completed["runId"], ended["runId"]},
            "An old artifact changed or a duplicate directory appeared")
    api.online()
    independent()
    return dict(completed=result, cancelled=cancelled)
