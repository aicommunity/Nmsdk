"""Replay a completed in-window Fig5 through the portal in a private browser and Qt profile."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import shutil

from application_browser import ApplicationBrowser
from application_interactive import added, approved, stimulus
from application_run import advance, checked, control, current, prepared, start, wait_completed
from background_designer import source_id
from designer_integration import Designer, verify_state
from desktop_integration import DesktopTemp, environment, fig5, launch
from dispatch_integration import Session, read, require, sha
from save_designer import snapshot
from schedule_delivery import TRACE
import worker_interactive as worker


class ReplayBrowser(ApplicationBrowser):
    def __init__(self, stack, args, session):
        self.commands = []
        super().__init__(stack, args, session)
        self.page.on("response", self._response)

    def _route(self, route):
        req = route.request
        if req.method == "POST" and req.url == self.session.url + "api/designer":
            body = req.post_data_json
            if "command" in body:
                # Do not export headers, cookies, local paths or read-only polling.
                self.commands.append(dict(path="/api/designer", method="POST", body=body))
        return super()._route(route)

    def _response(self, response):
        req = response.request
        if req.method == "POST" and req.url == self.session.url + "api/designer":
            body = req.post_data_json
            if "command" in body:
                for item in reversed(self.commands):
                    if item["body"] == body:
                        item["status"] = response.status
                        break

    def _schedule(self, run):
        if "replayOf" not in run or run["phase"] != "paused":
            return super()._schedule(run)
        self.expect(self.live.locator("#applicationStimulusForm")).to_be_hidden()
        for field in ("applicationTick", "applicationAmplitude", "applicationStimulate"):
            self.expect(self.live.locator("#" + field)).to_be_disabled()
        self.expect(self.live).to_have_attribute("data-scheduled", "4")
        self.expect(self.live).to_have_attribute("data-applied", "0")
        rows = self.live.locator("#applicationChanges > li")
        self.expect(rows).to_have_count(4)
        for index, event in enumerate(run["stimuli"]):
            node = rows.nth(index)
            for key in ("actor", "command", "tick", "amplitude"):
                self.expect(node).to_have_attribute("data-" + key, str(event[key]))
            self.expect(node).to_have_attribute("data-state", "pending")

    def observe(self, run):
        super().observe(run)
        for attr, key in (("receipt", "receiptSha256"), ("replay-of", "replayOf"),
                          ("original-receipt", "originalReceiptSha256"), ("comparison", "comparison")):
            self.expect(self.live).to_have_attribute("data-" + attr, run.get(key, ""))
        if run["phase"] == "completed":
            self.expect(self.live.locator("#applicationReceipt")).to_have_text(run["receiptSha256"])
        if "replayOf" not in run:
            self.expect(self.live.locator("#applicationComparison")).to_be_hidden()
            return
        self.expect(self.live.locator("#applicationReplay")).to_be_hidden()
        self.expect(self.live.locator("#applicationOriginalReceipt")).to_have_text(run["originalReceiptSha256"])
        self.expect(self.live.locator("#applicationDifference")).to_be_hidden()
        comparison = self.live.locator("#applicationComparison")
        self.expect(comparison).to_be_visible()
        listing = self.live.locator("#applicationChanges")
        require(listing.evaluate("(node) => node.scrollHeight <= node.clientHeight + 1"),
                "One of the four original commands is outside the visible journal")
        for text in (run["runId"], run["replayOf"], "совпали" if run["phase"] == "completed" else "Продолжить"):
            self.expect(comparison).to_contain_text(text)

    def replay(self, state, original):
        panel = self.page.locator("#designerPanel")
        self.expect(panel).to_have_attribute("data-revision", state["revision"])
        button = self.live.locator("#applicationReplay")
        self.expect(button).to_be_enabled()
        # A draft excludes a reset. The ordinary launch checkbox must have
        # no influence on the mode of the approved original.
        panel.locator("#designerValue").fill("0,5")
        self.expect(button).to_be_disabled()
        panel.locator("#designerReset").click()
        self.live.locator("#applicationInteractive").uncheck()
        for decline in (True, False):
            button.click()
            self.expect(self.live).to_have_attribute("data-state", "confirm")
            self.expect(self.live.locator("#applicationConfirmTitle")).to_contain_text(original["runId"])
            scope = self.live.locator("#applicationScope")
            self.expect(scope).to_contain_text(original["receiptSha256"])
            self.expect(scope).to_contain_text(state["revision"])
            if decline:
                self.live.locator("#applicationBack").click()
                self.expect(button).to_be_enabled()
                self.check()
        self._capture("confirm-replay")
        expected = dict(start(state, interactive=True), replayOf=original["runId"],
                        originalReceiptSha256=original["receiptSha256"])
        url = self.session.url + "api/designer"
        self.allowed = (url, expected)
        self.drop = "applicationStart"
        with self.page.expect_response(lambda r: r.request.method == "POST" and r.url == url
                                       and r.request.post_data_json["action"] == "applicationStart") as pending:
            self.live.locator("#applicationCommit").click()
        require(pending.value.status == 503 and pending.value.json() == dict(ok=False, error="outcome_unknown")
                and self.lost is not None, "Did not lose the accepted replay acknowledgement")
        body, status, reply = self.lost
        self.lost = None
        require(status == 200 and body == dict(expected, command=body["command"])
                and body["revision"] != original["source"]["revision"], "Replay used a stale address")
        run = checked(reply, state, body)
        require(run["replayOf"] == original["runId"] and run["originalReceiptSha256"] == original["receiptSha256"]
                and run["source"]["revision"] == state["revision"] and run["runId"] != original["runId"]
                and run["comparison"] == "pending" and run["firstDifference"] == ""
                and run["stimuli"] == original["stimuli"] and run["applied"] == 0,
                "The reset did not preserve the approved replay plan")
        self._recover_write(body, run)
        self.expect(self.live.locator("#applicationNote")).to_contain_text("подтверждена при сверке")
        self.observe(run)
        return run

    def finish(self, api, state, paused):
        body, reply = self.resume(paused)
        running = checked(reply, state, body)
        advance(paused, running, "browser", "running")
        self.expect(self.live).to_have_attribute("data-phase", "completed", timeout=135000)
        done = current(api, state)
        for key in ("runId", "source", "initiatedBy", "stimuli", "mode", "replayOf", "originalReceiptSha256"):
            require(done.get(key) == running.get(key) == paused.get(key), "Wrong completed run field " + key)
        require(done["phase"] == "completed" and done["ticks"] == 3200 and done["applied"] == 4 and
                done["control"] != running["control"] and done["command"] == body["command"] and
                done["actor"] == "browser", "Wrong terminal boundary or actor")
        self.result(done)
        fresh = api.inspect(state["id"])
        verify_state(fresh, 1, False, state)
        return done, fresh


def archive(root, run, primary=None, *, order=(2, 4, 1, 3)):
    """Derive the submission IDs in execution order independently of the stored journal."""
    key = run["runId"]
    home = root / key
    channel = source_id(run["source"]["channel"])
    schedule, changes = worker.events(key)
    for ordinal, command, change in zip(order, schedule, changes):
        for row in (command, change):
            row.update(commandId=str(ordinal), actor="replay" if primary else "browser", channelId=channel)
    request = read(home / "request.json")
    output = home / "output"
    require(sha(home / "receipt.json") == run["receiptSha256"]
            and sha(output / "manifest.json") == run["artifactSha256"]
            and sha(output / "trace.bin") == TRACE, "Published application digest mismatch")
    if not primary:
        approved(root, run)
        identity = dict(version=1, runId=key, channelId=channel, instanceId=run["source"]["id"])
        worker.verify(home, identity, request, "completed", sorted(schedule, key=lambda x: x["commandId"]),
                      changes, {})
        return
    prior = root / primary["runId"]
    for path in ("inputs.json", "snapshot/Model_00.xml", "snapshot/Parameters_00.xml", "output/trace.bin"):
        require((home / path).read_bytes() == (prior / path).read_bytes(), "Replay changed " + path)
    original = read(prior / "request.json")
    original["run"].update(runId=key, replayOf=primary["runId"])
    worker.same("replay request", original, request)
    worker.same("replay schedule", worker.compact(schedule), (output / "schedule.json").read_bytes())
    approval = dict(version=1, runId=key, instanceId=run["source"]["id"], replayOf=primary["runId"],
                    requestSha256=sha(home / "request.json"), originalReceiptSha256=primary["receiptSha256"],
                    originalBindingSha256=sha(prior / "binding.json"), scheduleSha256=sha(output / "schedule.json"))
    worker.same("replay approval", approval, read(home / "approval.json"))
    binding = dict(version=1, runId=key, approvalSha256=sha(home / "approval.json"),
                   receiptSha256=run["receiptSha256"])
    worker.same("replay binding", binding, read(home / "binding.json"))
    journal = dict(request, changes=changes, changeCount="4")
    manifest = dict(read(prior / "output/manifest.json"), version=3, runId=key, matches=True, firstDifference="",
                    requestSha256=approval["requestSha256"], approvalSha256=binding["approvalSha256"],
                    scheduleSha256=approval["scheduleSha256"], journalSha256=worker.sha(worker.compact(journal)))
    worker.same("replay manifest", manifest, read(output / "manifest.json"))
    result = dict(runId=key, outcome="completed", artifactSha256=run["artifactSha256"],
                  channels=[dict(channelId=channel, completedTicks="3200")])
    worker.same("replay receipt", dict(journal, result=result), read(home / "receipt.json"))


def missed_final(browser, api, state, prefix):
    """Keep the original page alive with only two accepted commands while another client runs Fig5."""
    browser.observe(prefix)
    browser.page.locator('nav a[href="#course"]').click()
    browser.expect(browser.page.locator("#course")).to_be_visible()
    browser.expect(browser.live).to_be_hidden()
    run = prefix
    for tick in (801, 802):  # The fourth command leaves the amplitude unchanged.
        body = stimulus(run, tick, .5)
        updated = checked(api.post(body), state, body)
        added(run, updated, "browser", tick, .5)
        run = updated
    body = control(run, "applicationResume")
    running = checked(api.post(body), state, body)
    advance(run, running, "browser", "running")
    primary, fresh = wait_completed(api, state, running)
    require(primary["stimuli"] == run["stimuli"] and primary["applied"] == 4, "Incomplete original")
    return primary, fresh


def return_to_replay(browser, api, fresh, primary, prefix):
    body = dict(start(fresh, interactive=True), replayOf=primary["runId"],
                originalReceiptSha256=primary["receiptSha256"])
    replay = checked(api.post(body), fresh, body)
    require(replay["phase"] == "paused" and replay["ticks"] == 0 and replay["comparison"] == "pending"
            and replay["replayOf"] == primary["runId"] and replay["originalReceiptSha256"] == primary["receiptSha256"]
            and replay["source"]["revision"] == fresh["revision"] != primary["source"]["revision"]
            and replay["stimuli"] == primary["stimuli"], "Wrong replay prepared during absence")
    # Do not reload or select the instance again. A new observer would miss this regression.
    browser.expect(browser.live).to_have_attribute("data-control", prefix["control"])
    browser.expect(browser.live).to_have_attribute("data-scheduled", "2")
    browser.page.locator('nav a[href="#control"]').click()
    browser.expect(browser.live).to_be_visible()
    browser.observe(replay)
    require(len(browser.commands) == 3, "Returning to the active Designer sent an extra write")
    return replay


def exercise(browser, api, state, root, gui, *, skip_final=False):
    body, reply = browser.start(state, interactive=True)
    run = checked(reply, state, body)
    frozen = prepared(root, run, state, "browser", gui, interactive=True)
    browser.observe(run)
    steps = ((800, .25), (800, .75)) if skip_final else ((801, .5), (800, .25), (802, .5), (800, .75))
    order = (1, 2, 3, 4) if skip_final else (2, 4, 1, 3)
    for tick, amplitude in steps:
        body, reply = browser.stimulate(run, tick, amplitude)
        updated = checked(reply, state, body)
        added(run, updated, "browser", tick, amplitude)
        run = updated
    primary, fresh = missed_final(browser, api, state, run) if skip_final else browser.finish(api, state, run)
    require(all(sha(p) == digest for p, digest in frozen.items()), "Primary snapshot was rewritten")
    archive(root, primary, order=order)
    before = snapshot(root / primary["runId"])
    replay = return_to_replay(browser, api, fresh, primary, run) if skip_final else browser.replay(fresh, primary)
    denied = stimulus(replay, 803, .125)
    api.conflict(denied, "replay_read_only")
    require(current(api, fresh) == replay, "Rejected live input changed the replay")
    completed, _ = browser.finish(api, fresh, replay)
    require(completed["comparison"] == "match" and completed["firstDifference"] == "",
            "The application did not confirm an exact match")
    archive(root, completed, primary, order=order)
    require(before == snapshot(root / primary["runId"]), "The replay changed its original")
    require({p.name for p in root.iterdir()} == {"identity.json", primary["runId"], replay["runId"]},
            "Missing or duplicate run directory")
    browser.check()
    writes = browser.commands
    actions = ["applicationStart"] + ["applicationStimulate"] * len(steps) + ["applicationResume"]
    if not skip_final:
        actions.extend(["applicationStart", "applicationResume"])
    require([item["body"]["action"] for item in writes] == actions
            and [item["status"] for item in writes] == ([200] * 4 if skip_final else [200] * 6 + [503, 200])
            and len({item["body"]["command"] for item in writes}) == len(actions),
            "Unexpected or duplicated browser write")
    report = dict(primary=primary, replay=completed, address=fresh, paused=replay, traceSha256=TRACE,
                  rejected=dict(path="/api/designer", method="POST", body=denied, status=409, error="replay_read_only"))
    if skip_final:
        report["beforeLeaving"] = run
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("gui", "console", "portal", "dispatcher", "project")
    for arg in paths:
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"), required=True)
    parser.add_argument("--missed-final", action="store_true", help="Leave the primary at two stimuli and return to its replay")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    for arg in paths:
        setattr(args, arg, getattr(args, arg).resolve(strict=True))
    files = fig5(args.project)
    with DesktopTemp(prefix="nm-rb-") as tmp, ExitStack() as stack:
        base = Path(tmp).resolve()
        instances, copies = base / "instances", base / "copies"
        for path in (instances, copies, base / "ipc"):
            path.mkdir(mode=0o700)
        session = Session(base, args.portal, args.dispatcher, args.console, args.project)
        session.env = environment(base, instances)
        session.env["NMSDK_PORTAL_COPIES"] = str(copies)
        stack.callback(session.close)
        root = base / "desktop-01/ApplicationRuns"
        known = {}
        key = launch(stack, args.gui, instances, files, known, copies=copies, application_runs=root,
                     language="ru" if args.browser == "chromium" else "en")
        session.start_manager()
        session.start_web()
        api = Designer(session, known)
        api.online()
        state = api.inspect(key)
        verify_state(state, 1, False)
        before = snapshot(root.parent / "Fig5")
        browser = ReplayBrowser(stack, args, session)
        report = exercise(browser, api, state, root, args.gui, skip_final=args.missed_final)
        require(before == snapshot(root.parent / "Fig5") and not any(copies.iterdir())
                and session.api()["runs"] == [] and fig5(args.project) == files, "Unexpected project or queue change")
        report.update(status="passed", browser=args.browser, gui_sha256=sha(args.gui),
                      commands=browser.commands, screenshots=browser.observer.visits if args.out else 0)
        if args.out:
            shutil.copytree(root, args.out / "desktop-01")
            for path, (digest, _, _) in snapshot(root).items():
                require(sha(args.out / "desktop-01" / path.relative_to(root)) == digest, "Incomplete archive export")
            suffix = "-missed-final" if args.missed_final else ""
            (args.out / f"commands{suffix}.json").write_bytes(worker.compact(browser.commands))
            (args.out / f"application-replay{suffix}.json").write_bytes(worker.compact(report))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
