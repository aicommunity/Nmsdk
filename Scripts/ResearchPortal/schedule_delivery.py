"""Verify HTTP delivery to the real dispatcher and Fig5 worker in a disposable workspace."""
import json
import math
import subprocess
import urllib.error
import urllib.request

from dispatch_integration import arguments, command, read, replace_once, require, session, sha, stop, submit, until
import worker_interactive as worker

TRACE = "04c0bfcf0896812bb9bdff202a3e3924a16002f82a951c036e586b4f14bd714f"
PILOT = ((800, .25), (800, .75), (801, .5), (802, .5))


def interactive():
    return dict(submit(True), mode="interactive")


def stimulate(key, tick, amplitude):
    return command("stimulate", id=key, tick=tick, amplitude=amplitude)


def rejected(s, body, reason):
    worker.same(body["action"], dict(ok=False, error=reason), s.api(body, status=409))


def malformed(s, body):
    # PortalServer rejects an invalid envelope before dispatch and does not send JSON.
    req = urllib.request.Request(s.url + "api/runs", data=worker.compact(body), headers={
        "Origin": s.url.rstrip("/"), "X-NeuroModeler": "portal", "Content-Type": "application/json"})
    try:
        with s.http.open(req, timeout=8) as response:
            raise ValueError(f"Malformed command accepted ({response.status}): {body}")
    except urllib.error.HTTPError as exc:
        with exc:
            require(exc.code == 400, f"Expected HTTP 400, got {exc.code}: {body}")


def accepted(s, message, key=None):
    response = s.api(message)
    if key is None:
        key = response["id"]
        require(isinstance(key, str) and key == str(int(key)) and 0 < int(key) < 2**64, "Invalid run ID")
    worker.same("acknowledgement", dict(ok=True, id=key), response)
    return key


def counters(row):
    values = tuple(row[k] for k in ("scheduled", "confirmed", "applied"))
    require(row["mode"] == "interactive" and all(type(n) is int for n in values)
            and 128 >= values[0] >= values[1] >= values[2] >= 0, f"Invalid delivery counters: {row}")
    return values


def paused(s, key, count):
    def confirmed():
        row = s.find(key)
        scheduled, seen, applied = counters(row)
        require(row["state"] not in ("failed", "cancelled", "completed") and row["ticks"] == applied == 0
                and scheduled == count, f"Unexpected state before resume: {row}")
        return row["state"] == "paused" and seen == count
    until(confirmed)


def deliver(s, body, count, pending):
    # A fast worker may already have confirmed the previous schedule. Retry
    # only a definite rejection and only after observing that confirmation.
    reply = s.api(body, status=None)
    if not reply["ok"]:
        worker.same("pending", dict(ok=False, error="schedule_pending"), reply)
        pending[body["action"]] += 1
        paused(s, body["id"], count)
        reply = s.api(body)
    worker.same("delivery", dict(ok=True, id=body["id"]), reply)


def expected(messages):
    schedule, changes = [], []
    previous, order = 1, 0
    for i, body in enumerate(messages, 1):
        tick, level = body["tick"], body["amplitude"]
        order = order + 1 if schedule and schedule[-1]["tick"] == str(tick) else 0
        target = dict(commandId=str(i), runId=body["id"], actor="browser", channelId="1", target=worker.TARGET)
        schedule.append(dict(target, tick=str(tick), value=level))
        changes.append(dict(target, completedTicks=str(tick), order=str(order),
                            modelTimeSeconds=tick / 8000, previous=previous, accepted=level))
        previous = level
    return schedule, changes


def verify(s, key, messages, outcome):
    folder = s.run_dir(key)
    request = read(folder / "request.json")
    run = request["run"]
    require(run["runId"] == key and run["mode"] == "interactive" and run["execution"] == "background"
            and run["initiatedBy"] == "browser" and request["initial"]["experiment"] == "neuron:variant:Fig5"
            and request["initial"]["engineSha256"] == sha(s.console), "Different execution or source")
    worker.same("channel", [dict(channelId="1", controls=[worker.TARGET], frequencyHz=8000, targetTicks="3200")],
                request["channels"])
    schedule, changes = expected(messages)
    completed = outcome == "completed"
    row = s.wait(key, outcome)
    n = len(messages)
    require(counters(row) == (n, n, n if completed else 0) and row["ticks"] == (3200 if completed else 0),
            f"Wrong terminal counts: {row}")
    identity = dict(version=1, runId=key, channelId="1", instanceId=run["instanceId"])
    report = {"id": key}
    trace = worker.verify(folder, identity, request, outcome, schedule, changes if completed else [], report)
    url = f"/{key}/result"
    if not completed:
        s.api(suffix=url, status=409)
        return report
    result = s.api(suffix=url)
    require(result["id"] == key and result["mode"] == "interactive" and result["matchesArchive"] is False
            and result["experiment"] == "neuron:variant:Fig5", "Wrong interactive result or archive claim")
    worker.same("HTTP changes", changes, result["changes"])
    data = result["data"]
    require(report["traceSha256"] == TRACE and data["kind"] == "run" and data["version"] == 1
            and data["columns"] == worker.COLUMNS and data["rows"] == len(data["samples"]) == 3200
            and data["hz"] == 8000, "Output differs from the independent worker pilot")
    for tick, (binary, sample) in enumerate(zip(worker.ROW.iter_unpack(trace), data["samples"])):
        require(list(binary) == sample and all(type(v) in (float, int) for v in sample),
                f"HTTP changed one of nine signals at tick {tick}")
    return report


def pilot(s, key, submission, pending, restart):
    paused(s, key, 0)
    folder = s.run_dir(key)
    marker = (folder / "started").read_bytes()
    request_hash = sha(folder / "request.json")
    messages = [stimulate(key, t, value) for t, value in PILOT]
    for i, message in enumerate(messages):
        deliver(s, message, i, pending)
        if restart and i == 1:
            paused(s, key, 2)
            schedule, _ = expected(messages[:2])
            worker.same("control", schedule, read(folder / "control.json")["schedule"])
            same_hash = worker.sha(worker.compact(schedule))
            require(read(folder / "progress.json")["scheduleSha256"] == same_hash, "Pause has another schedule")
            stop(s.manager)
            s.api(status=503)
            s.start_manager()
            paused(s, key, 2)
            accepted(s, submission, key)
            for old in messages[:2]:
                accepted(s, old, key)
            first = messages[0]
            rejected(s, dict(first, amplitude=math.nextafter(.25, 1.)), "command_conflict")
            rejected(s, dict(first, tick=801), "command_conflict")
            paused(s, key, 2)
            require((folder / "started").read_bytes() == marker and sha(folder / "request.json") == request_hash
                    and read(folder / "progress.json")["scheduleSha256"] == same_hash, "Restart replaced worker or input")
    resume = command("resume", id=key)
    deliver(s, resume, len(messages), pending)
    accepted(s, resume, key)
    report = verify(s, key, messages, "completed")
    accepted(s, messages[-1], key)
    rejected(s, stimulate(key, 0, .5), "run_already_finished")
    require(sha(folder / "request.json") == request_hash and (folder / "started").read_bytes() == marker,
            "Worker or initial request changed")
    return report


def recover_pending(s):
    submission = interactive()
    key = accepted(s, submission)
    paused(s, key, 0)
    event = stimulate(key, 800, .25)
    accepted(s, event, key)
    paused(s, key, 1)
    queue = s.api().get("queue")
    folder = s.run_dir(key)
    marker = (folder / "started").read_bytes()
    request = read(folder / "request.json")
    schedule, _ = expected([event])
    control = read(folder / "control.json")
    worker.same("confirmed schedule", schedule, control["schedule"])
    require(control["action"] == "pause" and control["command"] == event["command"], "Wrong pause command")
    stop(s.manager)

    # Simulate a crash after the worker acknowledged its pause, before the
    # dispatcher persisted delivery. Leave control.json and progress.json intact.
    index = s.home / "queue.json"
    data = read(index)
    row, = [r for r in data["runs"] if r["id"] == key]
    require(row["submission"] == submission["command"] and row["events"] == [event["command"]]
            and row["command"] == row["delivered"] == event["command"] and counters(row) == (1, 1, 0),
            "Expected one confirmed command before rollback")
    row.update(confirmed=0, delivered=row["submission"])
    # A pending schedule cannot point back to the original paused submission.
    row["command"] = row["submission"]
    damaged = worker.compact(data)
    index.write_bytes(damaged)
    try:
        refused = subprocess.run(s.manager_args, cwd=s.home.parent, env=s.env, stdin=subprocess.DEVNULL,
                                 capture_output=True, timeout=15)
        require(refused.returncode == 1 and b"READY" not in refused.stdout
                and b"Incorrect last stimulus" in refused.stderr and index.read_bytes() == damaged,
                f"Wrong refusal for inconsistent pending command: {refused.stderr[-240:]!r}")
    finally:
        row["command"] = event["command"]
        index.write_bytes(worker.compact(data))

    source, held = folder / "snapshot/README.md", folder / "held.md"
    until(lambda: replace_once(source, held), 5)
    try:
        s.start_manager()
        require(s.api().get("queue") == queue, "Queue changed on restart")

        def disconnected():
            state = s.find(key)
            require(state["state"] == "disconnected" and state["ticks"] == 0,
                    f"Missing input did not isolate the paused console: {state}")
            return counters(state) == (1, 1, 0)

        until(disconnected)
        accepted(s, event, key)
        rejected(s, command("resume", id=key), "invalid_transition")
        require(disconnected() and read(folder / "control.json") == control,
                "Replay or rejected resume changed the paused worker")
        cancel = command("cancel", id=key)
        accepted(s, cancel, key)
        # The worker can cancel. The dispatcher cannot certify a result against
        # an incomplete snapshot, even after the console has released its lock.
        failed = s.wait(key, "failed")
        until(lambda: not (folder / "worker.lock").exists())
        require(counters(failed) == (1, 1, 0) and failed["ticks"] == 0 and failed["diagnostic"]
                and not source.exists() and (folder / "started").read_bytes() == marker,
                f"Wrong recovery or terminal state: {failed}")
        worker.same("cancel control", dict(control, action="cancel", command=cancel["command"]),
                    read(folder / "control.json"))
        identity = dict(version=1, runId=key, channelId="1", instanceId=request["run"]["instanceId"])
        report = dict(id=key, dispatcher=failed["state"], confirmed=failed["confirmed"], applied=failed["applied"])
        worker.verify(folder, identity, request, "cancelled", schedule, [], report)
        s.api(suffix=f"/{key}/result", status=409)
        return report
    finally:
        until(lambda: replace_once(held, source), 5)


def refuse_corruption(s, key, remove):
    # Keep trace bytes, schedule and nested hashes consistent with the altered
    # journal where possible. Removing command 4 is invisible in all nine signals.
    folder = s.run_dir(key)
    receipt = folder / "receipt.json"
    manifest = folder / "output/manifest.json"
    record = read(receipt)
    end = record.pop("result")
    if remove:
        record["changes"].pop()
        record["changeCount"] = "3"
    else:
        record["changes"][0]["actor"] = "window"
    updated = dict(read(manifest), journalSha256=worker.sha(worker.compact(record)))
    manifest.write_bytes(worker.compact(updated))
    end["artifactSha256"] = sha(manifest)
    receipt.write_bytes(worker.compact(dict(record, result=end)))
    response = s.api(suffix=f"/{key}/result", status=409)
    require("data" not in response and "changes" not in response and s.find(key)["state"] == "failed",
            "Changed terminal journal still available")
    return response["error"]


def exercise(s):
    require(not s.api()["runs"], "Expected an empty private queue")
    pending = dict(stimulate=0, resume=0, cancel=0)
    queue = s.api()["queue"]
    require(len(queue) == 64 and set(queue) <= set("0123456789abcdef"), "Missing queue identity")
    other = ("0" if queue[0] != "0" else "1") + queue[1:]
    first, second = dict(interactive(), queue=queue), interactive()
    malformed(s, dict(first, queue=queue[:-1]))
    rejected(s, dict(first, queue=other), "workspace_changed")
    require(not s.api()["runs"], "A stale browser submission created a run")
    malformed(s, dict(first, paused=False))
    a = accepted(s, first)
    rejected(s, dict(first, queue=other), "workspace_changed")
    rejected(s, dict(command("resume", id=a), queue=other), "workspace_changed")
    rejected(s, dict(stimulate(a, 800, .25), queue=other), "workspace_changed")
    paused(s, a, 0)
    b = accepted(s, second)
    require(a != b and s.find(b)["state"] == "queued", "Second run is not independent")
    wrong = "1" if "1" not in (a, b) else "3" if "3" not in (a, b) else "4"
    rejected(s, stimulate(wrong, 800, .25), "unknown_run")
    rejected(s, stimulate(b, 800, .25), "invalid_transition")
    for patch in (dict(id="0"), dict(command="invalid"), dict(parameter="Delay"), dict(amplitude="0.5"),
                  dict(amplitude=True), dict(amplitude=-.1), dict(amplitude=1.1),
                  dict(tick=-1), dict(tick=3200), dict(tick=1.5)):
        malformed(s, dict(stimulate(a, 800, .25), **patch))
    primary = pilot(s, a, first, pending, True)
    repeat = pilot(s, b, second, pending, False)
    fixed = accepted(s, submit(True))
    row = s.wait(fixed, "paused")
    require(not {"mode", "scheduled", "confirmed", "applied"}.intersection(row), "Fixed list schema changed")
    rejected(s, stimulate(fixed, 800, .25), "interactive_only")
    accepted(s, command("cancel", id=fixed), fixed)
    s.wait(fixed, "cancelled")
    cancel = accepted(s, interactive())
    paused(s, cancel, 0)
    event = stimulate(cancel, 0, .25)
    deliver(s, event, 0, pending)
    deliver(s, command("cancel", id=cancel), 1, pending)
    cancelled = verify(s, cancel, [event], "cancelled")
    full = accepted(s, interactive())
    paused(s, full, 0)
    many = [stimulate(full, 3199, .5) for _ in range(128)]
    for i, message in enumerate(many):
        deliver(s, message, i, pending)
    paused(s, full, len(many))
    rejected(s, stimulate(full, 3199, .5), "schedule_full")
    accepted(s, many[0], full)
    accepted(s, command("cancel", id=full), full)
    capacity = verify(s, full, many, "cancelled")
    stop(s.manager)
    s.start_manager()
    accepted(s, first, a)
    require(len(s.api()["runs"]) == 5, "Command replay created another run")
    for key in (a, b):
        result = s.api(suffix=f"/{key}/result")
        require(result["id"] == key and len(result["changes"]) == 4, "Lost interactive result on restart")
    recovery = recover_pending(s)
    errors = dict(actor=refuse_corruption(s, a, False), omitted=refuse_corruption(s, b, True))
    require({p.name: sha(p) for p in s.project.iterdir()} == s.before, "Source project modified")
    return dict(status="passed", pilot=primary, repeat=repeat, cancelled=cancelled, capacity=capacity,
                queue=queue, pending=pending, recovery=recovery, corruptions=errors)


if __name__ == "__main__":
    with session(arguments()) as test:
        print(json.dumps(exercise(test), indent=2))
