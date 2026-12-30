"""Verify background replay over HTTP and the real Designer's Qt queue, offscreen."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import sys

from background_designer import request, source
from designer_integration import Designer, edit, project_files, valid_uuid, verify_state
from desktop_integration import DesktopTemp, environment, fig5, launch, uint64
from dispatch_integration import Session, command, read, require, sha, submit
from live_designer import step
from schedule_delivery import PILOT, TRACE, accepted, counters, paused, rejected, stimulate


def write(path, value):
    with path.open("x", encoding="utf-8") as file:
        json.dump(value, file, ensure_ascii=False, indent=2)


def primary(s, key, initial):
    row = s.wait(key, "completed")
    result = s.api(suffix=f"/{key}/result")
    digest = sha(s.run_dir(key) / "receipt.json")
    for item in (row, result):
        require(item["id"] == key and item["receiptSha256"] == digest
                and item.get("source") == initial and "initiatedBy" not in item
                and not {"replayOf", "originalReceiptSha256", "comparison", "firstDifference"} & item.keys(),
                "Wrong primary provenance")
    require(result["matchesArchive"] is (initial is None), "Unexpected comparison with published data")
    if initial:
        require(counters(row) == (4, 4, 4) and sha(s.run_dir(key) / "output/trace.bin") == TRACE,
                "The primary is not the independent four-command pilot")
    return dict(id=key, receiptSha256=digest)


def check_run(s, key, ref, actor, state):
    original = ref["id"]
    folder, source_folder = s.run_dir(key), s.run_dir(original)
    first, row = s.find(original), s.wait(key, state)
    complete = state == "completed"
    comparison = {"completed": "match", "paused": "pending", "cancelled": "unavailable"}[state]
    digest = sha(folder / "receipt.json") if complete else None
    require(key != original and first["state"] == "completed" and
            first["receiptSha256"] == ref["receiptSha256"] == sha(source_folder / "receipt.json"),
            "Replay changed the original")
    frozen = read(folder / "request.json")
    previous = read(source_folder / "request.json")
    run = frozen["run"]
    require(run["initiatedBy"] == actor and run["runId"] == key and run["replayOf"] == original
            and run["instanceId"] != previous["run"]["instanceId"] and frozen["initial"] == previous["initial"],
            "Wrong replay identity or initial conditions")
    require(row["ticks"] == (3200 if complete else 0), "Replay crossed the expected boundary")
    interactive = first.get("mode") == "interactive"
    if interactive:
        require(counters(row) == (4, 4, 4 if complete else 0), "Wrong replay counters")
    else:
        require("mode" not in row and "scheduled" not in row, "Fixed replay acquired controls")
    items = [row]
    if complete:
        result = s.api(suffix=f"/{key}/result")
        original_result = s.api(suffix=f"/{original}/result")
        items.append(result)
        require(result["data"] == original_result["data"] and digest != ref["receiptSha256"] and
                result["matchesArchive"] is (not interactive) and
                sha(folder / "output/trace.bin") == sha(source_folder / "output/trace.bin"),
                "Replay identity, trace or independent publication comparison is wrong")
        if interactive:
            expected = [dict(event, actor="replay", runId=key) for event in original_result["changes"]]
            require(len(expected) == 4 and result["changes"] == expected, "Wrong replay event order or actor")
        else:
            require("changes" not in result, "Fixed replay got an interactive journal")
    elif state == "cancelled":
        s.api(suffix=f"/{key}/result", status=409)
        receipt = read(folder / "receipt.json")["result"]
        require(receipt["outcome"] == "cancelled" and receipt["runId"] == key,
                "Cancelled replay has no matching receipt")
    for item in items:
        require(item["id"] == key and item["replayOf"] == original and
                item["originalReceiptSha256"] == ref["receiptSha256"] and
                item["comparison"] == comparison and item["firstDifference"] == "" and
                (item.get("initiatedBy") == "window" if actor == "window" else "initiatedBy" not in item) and
                item.get("source") == first.get("source") and item["experiment"] == first["experiment"] and
                (item["receiptSha256"] == digest if complete else "receiptSha256" not in item),
                "Wrong list or result binding")
    return row


def exercise(api, steps, driver, initial, other):
    s = api.session
    capture = dict(request(initial), mode="interactive")
    key = accepted(s, capture)
    paused(s, key, 0)
    for count, (tick, level) in enumerate(PILOT, 1):
        accepted(s, stimulate(key, tick, level), key)
        paused(s, key, count)
    accepted(s, command("resume", id=key), key)
    snapshot = primary(s, key, source(capture, False))
    paper = primary(s, accepted(s, submit()), None)
    # A queue replay must use the committed snapshot even when the editor
    # now displays a different unsaved revision of the very same project.
    edit_body = edit(initial, .5)
    changed = api.accepted(initial, edit_body, api.post(edit_body))
    write(steps / "primary.json", snapshot)
    write(steps / "paper.json", paper)
    (steps / "replay.flag").touch(exist_ok=False)
    step(steps, driver, "queue.flag", "23-paused")
    interactive = read(steps / "23.json")["acceptedId"]
    require(uint64(interactive) and read(steps / "22.json")["commandState"] == "unknown" and
            len(s.api()["runs"]) == 3, "Missing lost acknowledgement or duplicate replay")
    check_run(s, interactive, snapshot, "window", "paused")
    rejected(s, stimulate(interactive, 802, .5), "replay_read_only")
    step(steps, driver, "24-resume", "25-completed")
    fixed = read(steps / "25.json")["acceptedId"]
    require(uint64(fixed) and fixed != interactive, "Missing published replay")
    check_run(s, interactive, snapshot, "window", "completed")
    check_run(s, fixed, paper, "window", "completed")
    message = command("replay", queue=s.api()["queue"], replayOf=key,
                      originalReceiptSha256=snapshot["receiptSha256"], paused=True)
    third = accepted(s, message)
    accepted(s, message, third)
    check_run(s, third, snapshot, "browser", "paused")
    write(steps / "browser.json", dict(id=third))
    step(steps, driver, "26-cancel", "27-cancelled")
    check_run(s, third, snapshot, "browser", "cancelled")
    require((steps / "live.txt").read_text(encoding="utf-8").splitlines()[-1:] == ["OK PASS"],
            "Qt driver did not finish normally")
    require(api.inspect(initial["id"]) == changed and api.inspect(other["id"]) == other,
            "A replay changed an open project")
    rows = s.api()["runs"]
    require(len(rows) == 5 and {row["id"] for row in rows} == {key, paper["id"], interactive, fixed, third},
            "Unexpected commands or duplicate runs")
    commands = read(s.home / "queue.json")["commands"]
    deliveries = {token: event for token, event in commands.items() if event["request"]["action"] == "replay"}
    require(len(deliveries) == 3, "Retry produced a second replay command")
    for token, event in deliveries.items():
        ref = paper if event["id"] == fixed else snapshot
        require(valid_uuid(token) and event["request"] == dict(command=token, action="replay", replayOf=ref["id"],
                originalReceiptSha256=ref["receiptSha256"], paused=event["id"] != fixed) and
                event.get("initiatedBy", "browser") == ("browser" if event["id"] == third else "window"),
                "Unbound replay delivery")
    return dict(runs=rows, replays=deliveries, pilot_trace_sha256=TRACE, original=snapshot,
                paper=paper, interactive=interactive, fixed=fixed, cancelled=third)


def copy_steps(steps, out):
    """Keep the last observed dialog even when the offscreen driver exits early."""
    for path in [steps / "live.txt", *(steps / f"{number}.{suffix}"
                 for number in range(21, 28) for suffix in ("png", "json"))]:
        if path.is_file():
            target = out / (path.name if path.name == "live.txt" else "qt-" + path.name)
            shutil.copyfile(path, target)
            require(sha(target) == sha(path), "Incomplete capture " + path.name)


def evidence(s, steps, out):
    shots = {}
    measurements = []
    for number in range(21, 28):
        png = steps / f"{number}.png"
        require(png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n") and png.stat().st_size > 1000,
                f"Invalid Qt screenshot {number}")
        shots[str(number)] = sha(png)
        geometry = read(steps / f"{number}.json")["geometry"]
        require(geometry["step"] == str(number) and geometry["fits"] is True and not geometry["errors"]
                and len(geometry["headers"]) == 5 and all(h["width"] >= h["required"] > 0
                                                            and h["fits"] for h in geometry["headers"])
                and sum(row["whole"] for row in geometry["rows"]) == geometry["wholeRows"] > 0
                and all(row[name]["width"] >= row[name]["required"] > 0 and row[name]["fits"]
                        for row in geometry["rows"] for name in ("origin", "status", "ticks"))
                and geometry["description"]["fits"] and geometry["details"]["fits"]
                and (geometry["description"]["visible"] or number in (21, 22))
                and geometry["details"]["visible"] and "viewport" in geometry["details"],
                f"Invalid replay layout at step {number}")
        measurements.append(geometry)
    if out:
        shutil.copyfile(s.home / "queue.json", out / "queue.json")
        for row in s.api()["runs"]:
            folder = s.run_dir(row["id"])
            destination = out / row["id"]
            destination.mkdir()
            for name in ("request.json", "receipt.json", "approval.json", "binding.json", "output"):
                item = folder / name
                if item.is_dir():
                    shutil.copytree(item, destination / name)
                elif item.is_file():
                    shutil.copyfile(item, destination / name)
    return shots, measurements


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("portal", "dispatcher", "console", "gui", "driver", "project")
    for name in paths:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    for name in paths:
        setattr(args, name, getattr(args, name).resolve(strict=True))
    require(not args.driver.samefile(args.gui), "A separate live GuiLayoutAudit executable is required")
    files = fig5(args.project)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    with DesktopTemp(prefix="nm-rq-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances, copies = base / "instances", base / "copies"
        for folder in (instances, copies, base / "ipc"):
            folder.mkdir(mode=0o700)
        session = Session(base, args.portal, args.dispatcher, args.console, args.project)
        session.env = environment(base, instances)
        session.env["NMSDK_PORTAL_COPIES"] = str(copies)
        stack.callback(session.close)
        known = {}
        first = launch(stack, args.driver, instances, files, known, live=True, copies=copies)
        second = launch(stack, args.gui, instances, files, known, copies=copies)
        session.start_manager()
        session.start_web()
        api = Designer(session, known)
        api.online()
        original, other = api.inspect(first), api.inspect(second)
        for state in (original, other):
            verify_state(state, 1, False)
        before = project_files(base, files)
        steps = base / "desktop-01" / "steps"
        (steps / "russian.flag").touch(exist_ok=False)
        require((steps / "fixture.flag").is_file(), "Missing private Qt test fixture")
        try:
            report = exercise(api, steps, known[first][0], original, other)
        finally:
            if args.out:
                # The driver may terminate inside check(). Collect the PNG,
                # dimensions and live log before DesktopTemp removes the fixture.
                active_error = sys.exc_info()[0] is not None
                try:
                    copy_steps(steps, args.out)
                except (OSError, ValueError, RuntimeError) as error:
                    if not active_error:
                        raise
                    print(f"Partial Qt evidence: {error}", file=sys.stderr)
        require(project_files(base, files) == before and not any(copies.iterdir()),
                "Queue activity wrote to the original projects or created a saved copy")
        require({p.name: sha(p) for p in session.project.iterdir()} == session.before,
                "The dispatcher's project changed")
        report["screenshots"], report["geometry"] = evidence(session, steps, args.out)
    require(fig5(args.project) == files, "Original project changed")
    report.update(status="passed", gui_sha256=sha(args.gui), driver_sha256=sha(args.driver),
                  checks=["interactive snapshot", "published fixed run", "changed editor revision",
                          "injected stale receipt", "lost real acknowledgement", "byte-identical native retry",
                          "same worker schedule", "read-only replay", "replay actor", "trace equality",
                          "independent publication comparison", "native replay of published data",
                          "browser retry", "injected failed primary", "native cancellation",
                          "same-name designer isolation", "no implicit save", "seven measured queue layouts"])
    if args.out:
        write(args.out / "native-replay.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
