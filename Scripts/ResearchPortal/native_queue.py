"""Control one live queue from the Qt Designer and the local portal in both directions."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import tempfile

from background_designer import check_origin, check_snapshot, measure, refused, request, source
from designer_integration import Designer, edit, project_files, valid_uuid, verify_state
from desktop_integration import environment, fig5, instances_reply, launch, uint64
from dispatch_integration import Session, command, read, require, sha, stop, submit, until
from live_designer import step


def paused(session, key):
    row = session.wait(key, "paused")
    require(row["ticks"] == 0 and row["targetTicks"] == 3200, f"Run {key} advanced before resume")
    return row


def history(session, expected):
    # Origin of the start and origin of each subsequent action are independent.
    # Compare all accepted commands, including their precise targets, after the restart.
    events = read(session.home / "queue.json")["commands"]
    actual = []
    for token, event in events.items():
        body = event["request"]
        require(valid_uuid(token) and token == body["command"], "Unbound queue command")
        if body["action"] != "submit":
            require(body["id"] == event["id"], "Control affected another run")
        actual.append((event["id"], body["action"], event.get("initiatedBy", "browser")))
    require(sorted(actual) == sorted(expected), f"Unexpected queue history {actual}")


def exercise(api, steps, driver, browser, original, other):
    s = api.session

    def signal(name, ack, target=None):
        if target is not None:
            require(uint64(target), f"Invalid target {target}")
            with (steps / (name[:2] + ".id")).open("x", encoding="ascii") as out:
                out.write(target)
        step(steps, driver, name, ack)
        return read(steps / (ack[:2] + ".json"))

    def unchanged():
        require(driver.poll() is None and all(p.poll() is None for p, _ in api.known.values()),
                "A designer terminated unexpectedly")
        require(api.inspect(original["id"]) == changed and api.inspect(other["id"]) == other,
                "Queue action modified a designer or crossed identities")

    first = signal("queue.flag", "01-prepared")
    require(first["online"] is True and first["commandState"] == "confirm" and
            first["revision"] == original["revision"] and first["amplitude"] == 1,
            "The original Qt confirmation did not match the live channel")
    if browser:
        body, reply = browser.edit(original, 0.5)
    else:
        body = edit(original, 0.5)
        reply = api.post(body)
    changed = api.accepted(original, body, reply)
    rejected = signal("02-changed", "02-rejected")
    require(rejected["commandState"] == "rejected" and rejected["errorCode"] == "revision_conflict",
            "The outdated Qt confirmation was not rejected")
    api.online()
    unchanged()
    accepted = signal("03-submit", "04-paused")
    prepared = read(steps / "03.json")
    require(prepared["revision"] == changed["revision"] and prepared["amplitude"] == 0.5 and
            prepared["commandState"] == "confirm", "Second confirmation used outdated inputs")
    key = accepted["acceptedId"]
    require(accepted["commandState"] == "accepted" and uint64(key), "No accepted run in Qt")
    row = paused(s, key)
    token = row["source"]["command"]
    require(valid_uuid(token), "Invalid Qt submission identifier")
    submission = dict(request(changed), command=token)
    expected = source(submission, True)
    check_origin(row, expected)
    directory = s.run_dir(key)
    require(row.get("initiatedBy") == "window" and
            read(directory / "request.json")["run"]["initiatedBy"] == "window",
            "The run does not identify the Qt window as initiator")
    binding = check_snapshot(s, key, expected)
    marker = (directory / "started").read_bytes()
    refused(s, submission, "command_conflict")
    events = [(key, "submit", "window")]
    history(s, events)
    if browser:
        browser.observe(key, expected)

    stop(s.manager)
    s.api(status=503)
    offline = signal("05-offline", "05-disconnected")
    require(offline["online"] is False, "Dialog retained an expired connection")
    s.start_manager()
    recovered = signal("06-restart", "06-recovered")
    require(recovered["online"] is True and recovered["acceptedId"] == key, "Qt lost the paused run")
    until(lambda: all(instances_reply(s, api.known).get(k) == "online" for k in api.known), 20)
    unchanged()
    check_origin(paused(s, key), expected)
    require((directory / "started").read_bytes() == marker and len(s.api()["runs"]) == 1,
            "Restart replaced the worker or duplicated the submission")
    refused(s, submission, "command_conflict")
    if browser:
        browser.observe(key, expected)
        browser.resume(key)
    else:
        s.api(command("resume", id=key))
    result = measure(s, key, expected)
    signal("07-complete", "07-observed")
    require(s.find(key).get("initiatedBy") == s.api(suffix=f"/{key}/result").get("initiatedBy") == "window"
            and check_snapshot(s, key, expected) == binding, "Completion lost the native origin or snapshot")
    events.append((key, "resume", "browser"))
    history(s, events)
    if browser:
        browser.result(key, expected)

    # Reverse direction. The portal submits the published Fig5, and the
    # actual selected row in the Qt table determines the target of resume.
    second = browser.submit_paused() if browser else s.api(submit(paused=True))["id"]
    published = paused(s, second)
    require(published["experiment"] == "neuron:variant:Fig5" and "source" not in published
            and published.get("initiatedBy", "browser") == "browser"
            and read(s.run_dir(second) / "request.json")["run"]["initiatedBy"] == "browser",
            "Unexpected origin of the published exercise")
    signal("08-resume", "08-completed", second)
    require(s.wait(second, "completed")["ticks"] == 3200, "Qt did not finish the published exercise")
    reference = s.verify(second)
    require(result["sha256"] != reference["sha256"], "Half amplitude reused the published trace")
    events.extend([(second, "submit", "browser"), (second, "resume", "window")])

    third = s.api(submit(paused=True))["id"]
    paused(s, third)
    signal("09-review", "09-kept", third)
    paused(s, third)
    events.append((third, "submit", "browser"))
    history(s, events)
    require(not (s.run_dir(third) / "receipt.json").exists(), "Declining cancellation committed a receipt")
    signal("10-cancel", "10-cancelled")
    require((steps / "live.txt").read_text(encoding="utf-8").splitlines()[-1:] == ["OK PASS"],
            "Qt driver did not finish normally")
    end = read(s.run_dir(third) / "receipt.json")["result"]
    require(s.wait(third, "cancelled")["ticks"] == 0 and end["outcome"] == "cancelled" and
            end["runId"] == third and end["channels"] == [{"channelId": "1", "completedTicks": "0"}],
            "Wrong cancellation target or worker advanced while paused")
    s.api(suffix=f"/{third}/result", status=409)
    events.append((third, "cancel", "window"))
    history(s, events)
    rows = s.api()["runs"]
    require(len(rows) == 3 and {r["id"]: r["state"] for r in rows} ==
            {key: "completed", second: "completed", third: "cancelled"}, "Wrong final queue")
    unchanged()
    if browser:
        browser.check()
    return {"native": result, "published": reference, "commands": len(events), "runs": len(rows)}


def captures(steps, out):
    shots = []
    for i in range(1, 11):
        name = f"{i:02}"
        png = steps / f"{name}.png"
        require(png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"), f"Invalid Qt screenshot {name}")
        shots.append(sha(png))
        if out:
            shutil.copyfile(png, out / f"qt-{name}.png")
            shutil.copyfile(steps / f"{name}.json", out / f"qt-{name}.json")
    require(shots[0] != shots[2] and shots[4] != shots[5] and shots[8] != shots[9],
            "Qt captures did not distinguish amplitude, connectivity or cancellation")
    if out:
        shutil.copyfile(steps / "live.txt", out / "live.txt")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("portal", "dispatcher", "console", "gui", "driver", "project")
    for name in paths:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--schedule", action="store_true")
    args = parser.parse_args()
    for name in paths:
        setattr(args, name, getattr(args, name).resolve(strict=True))
    require(not args.driver.samefile(args.gui), "A separate live GuiLayoutAudit executable is required")
    files = fig5(args.project)
    with tempfile.TemporaryDirectory(prefix="nm-q-") as root, ExitStack() as stack:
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
        require(all(original[k] != other[k] for k in ("project", "id", "pid")) and
                original["channels"][0]["channel"] != other["channels"][0]["channel"],
                "Two independent desktops share an address")
        before = project_files(base, files)
        steps = base / "desktop-01" / "steps"
        if args.browser != "firefox":
            (steps / "russian.flag").touch(exist_ok=False)
        require((steps / "fixture.flag").is_file(), "Missing private Qt test fixture")
        browser = None
        if args.browser:
            from native_browser import NativeBrowser
            browser = NativeBrowser(stack, args, session)
        elif args.out:
            args.out.mkdir(parents=True, exist_ok=False)
        if args.schedule:
            from schedule_clients import exercise as scheduled_run
            report = scheduled_run(api, steps, known[first][0], browser, original, other, args.out)
        else:
            report = exercise(api, steps, known[first][0], browser, original, other)
            captures(steps, args.out)
        require(project_files(base, files) == before and not any(copies.iterdir()),
                "Queue activity wrote to the original projects or created a saved copy")
        require({p.name: sha(p) for p in session.project.iterdir()} == session.before,
                "The dispatcher's project changed")
    require(fig5(args.project) == files, "Original project changed")
    checks = ["same-name designers", "native preparation", "portal edit", "stale confirmation",
              "native pause at zero", "window origin", "typed snapshot", "cross-origin replay refused",
              "offline controls disabled", "dispatcher recovery", "same worker", "portal resume",
              "native response digest", "published exercise", "native resume", "cancel declined",
              "cancel confirmed", "six command origins", "second designer unchanged", "no implicit save",
              "late confirmation invalidated", "lost reply with same command retry", "changed queue refused"]
    if args.browser:
        checks += ["browser provenance", "incomplete result rejected", "browser resume and submit"]
    if args.schedule:
        checks = ["Qt interactive run", "worker acknowledgement on pause", "four mixed commands",
                  "same signal and trace as worker", "portal resume", "Qt cancellation of second run",
                  "no implicit save", "unchanged projects"]
        if args.browser:
            checks += ["browser input validation", "omission refused", "journal navigation"]
    print(json.dumps(dict(report, status="passed", browser=args.browser, checks=checks,
                          gui_sha256=sha(args.gui), driver_sha256=sha(args.driver)), indent=2))


if __name__ == "__main__":
    main()
