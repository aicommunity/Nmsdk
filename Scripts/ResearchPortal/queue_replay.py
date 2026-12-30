"""Verify queued Fig5 replay and recovery through the local HTTP API, without a browser."""
import argparse
from contextlib import ExitStack
import http.client
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit

from dispatch_integration import Session, command, read, replace_once, require, sha, stop, submit, until
from schedule_delivery import PILOT, TRACE, accepted, counters, expected, interactive, malformed, pilot, rejected, stimulate
from worker_interactive import COLUMNS, FILES, ROW, compact, difference, same
from worker_replay import alter_signal


def replay(queue, original, paused=False):
    return command("replay", queue=queue, replayOf=original["id"],
                   originalReceiptSha256=original["receiptSha256"], paused=paused)


def lost_reply(s, message):
    """Wait for durable acceptance on a second connection without reading the first response."""
    seen = {row["id"] for row in s.api()["runs"]}
    address = urlsplit(s.url)
    conn = http.client.HTTPConnection(address.hostname, address.port, timeout=10)
    try:
        conn.request("POST", "/api/runs", compact(message), {"Origin": s.url.rstrip("/"),
                     "X-NeuroModeler": "portal", "Content-Type": "application/json"})
        row, = until(lambda: [r for r in s.api()["runs"] if r["id"] not in seen])
        same("lost submission", message["replayOf"], row["replayOf"])
        return row["id"]
    finally:
        conn.close()


def primary(s, key):
    row = s.wait(key, "completed")
    same("primary receipt", sha(s.run_dir(key) / "receipt.json"), row["receiptSha256"])
    require(not {"replayOf", "originalReceiptSha256", "comparison", "firstDifference"}.intersection(row),
            "Primary reported replay metadata")
    same("primary result receipt", row["receiptSha256"], s.api(suffix=f"/{key}/result")["receiptSha256"])
    return row


def linked(row, original, comparison):
    require(row["id"] != original["id"] and row["replayOf"] == original["id"] and
            row["originalReceiptSha256"] == original["receiptSha256"] and row["comparison"] == comparison and
            row.get("initiatedBy", "browser") == "browser", f"Replay identity mismatch: {row.get('id')}")
    for key in ("experiment", "mode", "source"):
        same("preserved " + key, original.get(key), row.get(key))
    require(isinstance(row["firstDifference"], str) and
            bool(row["firstDifference"]) == (comparison == "different"), "Inconsistent comparison")
    complete = comparison in ("match", "different")
    same("receipt visibility", complete, "receiptSha256" in row)
    if "state" in row:
        same("completed state", complete, row["state"] == "completed")
        same("ticks", 3200 if complete else 0, row["ticks"])
        if "mode" in original:
            same("delivery", (4, 4, 4 if complete else 0), counters(row))
        else:
            require(not {"scheduled", "confirmed", "applied", "unconfirmed"}.intersection(row), "Fixed counters")


def frozen(folder):
    files = ("request.json", "inputs.json", "receipt.json", *("snapshot/" + n for n in FILES),
             *(p.relative_to(folder).as_posix() for p in (folder / "output").iterdir()))
    return {name: sha(folder / name) for name in files}


def verify(s, original, key, outcome="match", pristine=None):
    cancelled = outcome == "cancelled"
    row = s.wait(key, "cancelled" if cancelled else "completed")
    comparison = "unavailable" if cancelled else outcome
    linked(row, original, comparison)
    old, home = s.run_dir(original["id"]), s.run_dir(key)
    receipt = read(home / "receipt.json")
    result = receipt.pop("result")
    request = read(old / "request.json")
    instance = receipt["run"]["instanceId"]
    require(instance != request["run"]["instanceId"], "Replay reused the primary instance")
    request["run"].update(runId=key, instanceId=instance, replayOf=old.name, initiatedBy="browser")
    same("frozen request", compact(request), (home / "request.json").read_bytes())
    for name in ("inputs.json", *("snapshot/" + n for n in FILES)):
        same(name, sha(old / name), sha(home / name))
    approval = dict(version=2, runId=key, replayOf=old.name, instanceId=instance, initiatedBy="browser",
                    requestSha256=sha(old / "request.json"), receiptSha256=original["receiptSha256"])
    plan, changes = [], []
    if "mode" in original:
        # Derive the authorization from client input, never from output/schedule.json.
        commands, applied = expected([stimulate(old.name, tick, level) for tick, level in PILOT])
        approval["schedule"] = commands
        plan = [dict(event, runId=key, actor="replay") for event in commands]
        if not cancelled:
            changes = [dict(event, runId=key, actor="replay") for event in applied]
    same("approval", compact(approval), (home / "approval.json").read_bytes())
    same("sealed schedule", compact(plan), (home / "output/schedule.json").read_bytes())
    same("executed journal", dict(request, changes=changes, changeCount=str(len(changes))), receipt)
    manifest = read(home / "output/manifest.json")
    pin = sha(home / "receipt.json")
    same("result", dict(runId=key, outcome=row["state"], artifactSha256=sha(home / "output/manifest.json"),
         channels=[dict(channelId=request["channels"][0]["channelId"], completedTicks=str(row["ticks"]))]), result)
    same("binding", dict(version=1, runId=key, approvalSha256=sha(home / "approval.json"), receiptSha256=pin),
         read(home / "binding.json"))
    trace = (home / "output/trace.bin").read_bytes()
    require(manifest["matches"] is (outcome == "match") and manifest["firstDifference"] == row["firstDifference"]
            and manifest["traceSha256"] == sha(home / "output/trace.bin")
            and manifest["scheduleSha256"] == sha(home / "output/schedule.json")
            and manifest["approvalSha256"] == sha(home / "approval.json"), "Inconsistent replay manifest")
    if cancelled:
        same("zero-tick cancellation", b"", trace)
        s.api(suffix=f"/{key}/result", status=409)
        return row
    same("published receipt", pin, row["receiptSha256"])
    require(pin != original["receiptSha256"], "Returned primary receipt instead of independent replay")
    reply = s.api(suffix=f"/{key}/result")
    linked(reply, original, comparison)
    same("result identity", (key, pin, row["firstDifference"]),
         (reply["id"], reply["receiptSha256"], reply["firstDifference"]))
    if "mode" in original:
        same("HTTP changes", changes, reply["changes"])
        same("interactive reference", TRACE, manifest["traceSha256"])
    else:
        require("changes" not in reply, "Fixed replay exposed a journal")
    same("publication comparison", "mode" not in original and "source" not in original, reply["matchesArchive"])
    reference = (old / "output/trace.bin").read_bytes()
    delta = difference(reference, trace)
    if pristine is not None:
        match = re.fullmatch(r"CSNM\.Output\[2\] at tick 123: expected ([^,]+), observed (.+)", row["firstDifference"])
        require(match and delta and delta["tick"] == 123 and delta["column"] == "CSNM.Output[2]" and
                float(match[1]) == delta["reference"] and float(match[2]) == delta["actual"], "Wrong first difference")
    expected_trace = pristine if pristine is not None else reference
    require(trace == expected_trace, f"Different replay bytes: {difference(expected_trace, trace)}")
    data = reply["data"]
    require(data["columns"] == COLUMNS and data["hz"] == 8000 and
            data["rows"] == len(data["samples"]) == len(trace)//ROW.size == 3200, "Invalid Fig5 series")
    for i, sample in enumerate(ROW.iter_unpack(trace)):
        shown = data["samples"][i]
        require(list(sample) == shown and all(type(x) in (float, int) for x in shown), f"HTTP changed tick {i}")
    return row


def designer_case(s, stack, gui, files, queue):
    from background_designer import check_snapshot, measure, request, source
    from designer_integration import Designer
    from desktop_integration import instances_reply, launch
    from save_designer import snapshot, update
    base, known = s.home.parent, {}
    copies = base / "copies"
    key = launch(stack, gui, base / "instances", files, known, copies=copies)
    api = Designer(s, known)
    api.online()
    project = base / "desktop-01/Fig5"
    before = snapshot(project, copies)
    state = update(api, api.inspect(key), .5)
    body = request(state)
    primary_id = accepted(s, body)
    s.wait(primary_id, "paused")
    stop(known[key][0])
    until(lambda: all(value == "disconnected" for value in instances_reply(s, known).values()), 15)
    same("no implicit save", before, snapshot(project, copies))
    project.rename(project.with_name("detached"))
    accepted(s, command("resume", id=primary_id), primary_id)
    origin = source(body, True)
    measure(s, primary_id, origin)
    check_snapshot(s, primary_id, origin)
    original = primary(s, primary_id)
    before = frozen(s.run_dir(primary_id))
    replica = verify(s, original, accepted(s, replay(queue, original)))
    same("closed Designer primary", before, frozen(s.run_dir(primary_id)))
    return dict(primary=original, replay=replica)


def try_pause(s, key):
    # A short run can finish entirely between two HTTP polls. A request
    # racing its final block can also be accepted too late to hold the clock.
    def started():
        state = s.find(key)["state"]
        require(state not in ("failed", "cancelled"), "Unexpected terminal state before pause")
        return state if state in ("running", "completed") else None
    if until(started) == "completed":
        return "completed_before_poll"
    body = command("pause", id=key)
    reply = s.api(body, status=None)
    if not reply["ok"]:
        same("late pause", "run_already_finished", reply["error"])
        return "completed_before_request"
    accepted(s, body, key)
    until(lambda: s.find(key)["state"] in ("paused", "completed"))
    if s.find(key)["state"] == "paused":
        accepted(s, command("resume", id=key), key)
        return "paused_and_resumed"
    return "completed_during_pause"


def exercise(s, stack, args, files):
    queue = s.api()["queue"]
    report = dict(queue=queue, engineSha256=sha(s.console))
    if args.gui:
        report["designer"] = designer_case(s, stack, args.gui, files, queue)
    fixed = primary(s, accepted(s, submit()))
    s.verify(fixed["id"])
    submission = interactive()
    key = accepted(s, submission)
    pilot(s, key, submission, dict(stimulate=0, resume=0, cancel=0), False)
    original = primary(s, key)
    before = frozen(s.run_dir(key))
    body = replay(queue, original, True)
    wrong = "0" * 64
    for patch in (dict(replayOf=0), dict(originalReceiptSha256="x"), dict(paused=1), dict(schedule=[])):
        malformed(s, dict(body, **patch))
    rejected(s, {k: v for k, v in body.items() if k != "queue"}, "workspace_changed")
    rejected(s, dict(body, queue=wrong), "workspace_changed")
    rejected(s, dict(body, originalReceiptSha256=wrong), "replay_changed")
    replay_id = lost_reply(s, body)
    paused = s.wait(replay_id, "paused")
    linked(paused, original, "pending")
    marker = s.run_dir(replay_id) / "started"
    pid = marker.read_bytes()
    stop(s.manager)
    s.api(status=503)
    s.start_manager()
    same("same queue", queue, s.api()["queue"])
    accepted(s, body, replay_id)
    rejected(s, dict(body, paused=False), "command_conflict")
    rejected(s, dict(body, originalReceiptSha256=wrong), "command_conflict")
    rejected(s, dict(body, queue=wrong), "workspace_changed")
    rejected(s, stimulate(replay_id, 802, .5), "replay_read_only")
    rejected(s, command("pause", id=replay_id), "invalid_transition")
    linked(s.wait(replay_id, "paused"), original, "pending")
    same("same worker", pid, marker.read_bytes())
    waiting = accepted(s, replay(queue, original))
    linked(s.find(waiting), original, "pending")
    same("second run queued", "queued", s.find(waiting)["state"])
    accepted(s, command("cancel", id=waiting), waiting)
    report["cancelBeforeStart"] = verify(s, original, waiting, "cancelled")
    require(not (s.run_dir(waiting) / "started").exists(), "A cancelled waiting job started")
    accepted(s, command("resume", id=replay_id), replay_id)
    stop(s.web)
    until((s.run_dir(replay_id) / "receipt.json").is_file, 90)
    s.start_web()
    completed = verify(s, original, replay_id)
    accepted(s, body, replay_id)
    rejected(s, replay(queue, completed), "replay_unavailable")
    same("primary untouched", before, frozen(s.run_dir(key)))
    report["interactive"] = dict(primary=original, paused=paused, replay=completed)
    cancelled = accepted(s, replay(queue, fixed, True))
    linked(s.wait(cancelled, "paused"), fixed, "pending")
    accepted(s, command("cancel", id=cancelled), cancelled)
    report["cancelPaused"] = verify(s, fixed, cancelled, "cancelled")
    automatic = accepted(s, replay(queue, fixed))
    report["fixed"] = dict(primary=fixed, pause=try_pause(s, automatic), replay=verify(s, fixed, automatic))

    # An independently consistent but numerically altered archive. Only this
    # disposable primary and its trusted queue pin change while the manager is off.
    changed = primary(s, accepted(s, submit()))
    folder = s.run_dir(changed["id"])
    pristine = (folder / "output/trace.bin").read_bytes()
    until(lambda: not (folder / "worker.lock").exists())
    stop(s.manager)
    alter_signal(folder)
    index = s.home / "queue.json"
    journal = read(index)
    row, = [r for r in journal["runs"] if r["id"] == changed["id"]]
    row["receiptSha256"] = sha(folder / "receipt.json")
    index.write_bytes(compact(journal))
    s.start_manager()
    rejected(s, replay(queue, changed), "replay_changed")
    changed = primary(s, changed["id"])
    different = accepted(s, replay(queue, changed))
    report["different"] = dict(primary=changed, replay=verify(s, changed, different, "different", pristine))
    stop(s.manager)
    s.start_manager()
    same("persistent comparison", report["different"]["replay"], verify(s, changed, different, "different", pristine))
    same("persistent interactive", completed, verify(s, original, replay_id))
    accepted(s, body, replay_id)

    # No result lookup first: eligibility must be rechecked even when the
    # list still advertises a completed primary.
    missing = primary(s, accepted(s, submit()))
    held_replay = accepted(s, replay(queue, missing, True))
    linked(s.wait(held_replay, "paused"), missing, "pending")
    held_job = s.run_dir(held_replay)
    held_pid = (held_job / "started").read_bytes()
    source = s.run_dir(missing["id"]) / "snapshot/README.md"
    held = s.home / "held.md"
    until(lambda: replace_once(source, held))
    try:
        ids = [row["id"] for row in s.api()["runs"]]
        same("previously completed", "completed", s.find(missing["id"])["state"])
        rejected(s, replay(queue, missing), "replay_unavailable")
        same("no reservation on refusal", ids, [row["id"] for row in s.api()["runs"]])
        s.api(suffix=f"/{missing['id']}/result", status=409)
        # Keep the original unavailable while the dispatcher restarts. A
        # detached worker must remain cancellable, never credited as matched.
        same("failed primary", "failed", s.find(missing["id"])["state"])
        stop(s.manager)
        s.start_manager()
        same("workspace after loss", queue, s.api()["queue"])
        orphan = s.wait(held_replay, "disconnected")
        linked(orphan, missing, "pending")
        same("held worker", held_pid, (held_job / "started").read_bytes())
        accepted(s, command("cancel", id=held_replay), held_replay)
        end = s.wait(held_replay, "failed")
        linked(end, missing, "unavailable")
        require(not (held_job / "worker.lock").exists(), "Replay process did not release its lock")
        same("cancel control delivered", "cancel", read(held_job / "control.json")["action"])
        same("no unverified output", [], list((held_job / "output").iterdir()))
        require(not (held_job / "receipt.json").exists(), "Published unverifiable receipt")
        report["orphan"] = dict(held=orphan, final=end)
    finally:
        until(lambda: replace_once(held, source))
    report["missingSnapshot"] = missing["id"]
    stop(s.manager)
    s.start_manager()
    same("released slot", end, s.find(held_replay))
    recovered = accepted(s, replay(queue, fixed))
    report["afterLoss"] = verify(s, fixed, recovered)
    expected_ids = {key, replay_id, waiting, cancelled, fixed["id"], automatic, changed["id"], different,
                    missing["id"], held_replay, recovered}
    if "designer" in report:
        expected_ids.update(row["id"] for row in report["designer"].values())
    same("one run per confirmed submission", sorted(expected_ids), sorted(r["id"] for r in s.api()["runs"]))
    same("immutable installed project", s.before, {p.name: sha(p) for p in s.project.iterdir()})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("portal", "dispatcher", "console", "project", "gui", "out"):
        parser.add_argument("--" + arg, type=Path, required=arg not in ("gui", "out"))
    args = parser.parse_args()
    for arg in ("portal", "dispatcher", "console", "project", "gui"):
        if getattr(args, arg):
            setattr(args, arg, getattr(args, arg).resolve(strict=True))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    from desktop_integration import DesktopTemp, environment, fig5
    files = fig5(args.project)
    with DesktopTemp(prefix="nm-qr-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        for name in ("ipc", "instances", "copies"):
            (base / name).mkdir(mode=0o700)
        s = Session(base, args.portal, args.dispatcher, args.console, args.project)
        s.env = environment(base, base / "instances")
        s.env["NMSDK_PORTAL_COPIES"] = str(base / "copies")
        stack.callback(s.close)
        s.start_manager()
        s.start_web()
        report = exercise(s, stack, args, files)
        same("original Fig5", files, fig5(args.project))
        report["status"] = "passed"
        if args.out:
            stop(s.web)
            stop(s.manager)
            shutil.copyfile(s.home / "queue.json", args.out / "queue.json")
            for row in read(s.home / "queue.json")["runs"]:
                folder = s.run_dir(row["id"])
                if row["id"] == report["orphan"]["final"]["id"]:
                    names = ("request.json", "inputs.json", "control.json", "approval.json", "started",
                             "progress.json", *("snapshot/" + n for n in FILES))
                else:
                    names = (*frozen(folder), "approval.json", "binding.json")
                for name in names:
                    if (folder / name).is_file():
                        target = args.out / "runs" / row["id"] / name
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(folder / name, target)
                        same("exported " + name, sha(folder / name), sha(target))
            (args.out / "queue-replay.json").write_bytes(compact(report))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
