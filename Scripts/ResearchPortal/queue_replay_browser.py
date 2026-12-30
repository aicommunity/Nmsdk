"""Verify Fig5 queue replay in an isolated browser, dispatcher and worker session."""
from contextlib import ExitStack
from copy import deepcopy
import json
import shutil

from designer_integration import valid_uuid
from dispatch_integration import arguments, command, read, require, session, sha, submit
from native_browser import NativeBrowser
from schedule_clients import add, inspect
from schedule_delivery import PILOT, interactive, paused, stimulate, verify


class QueueBrowser(NativeBrowser):
    def __init__(self, stack, args, test):
        self.commands = []
        self.confirmations = []
        self.drop = self.lost = self.mask = None
        super().__init__(stack, args, test)
        self.url = test.url + "api/runs"
        self.expect(self.page.locator("#connection")).to_have_attribute("data-state", "online")

    def _route(self, route):
        request = route.request
        if request.url == self.session.url + "api/runs":
            if request.method == "GET" and self.mask is not None:
                return route.fulfill(status=200, json=self.mask)
            if request.method == "POST":
                body = request.post_data_json
                self.commands.append(body)
                if self.drop and valid_uuid(body.get("command")) and body == dict(self.drop, command=body["command"]):
                    self.drop = None
                    # Lose the HTTP acknowledgement only after the actual dispatcher accepts the command.
                    response = route.fetch(max_redirects=0)
                    self.lost = (body, response.status, response.json())
                    return route.fulfill(status=503, json=dict(ok=False, error="outcome_unknown"))
        return super()._route(route)

    def confirmation_bounds(self, focus, short=False):
        # Do not let Playwright scroll the controls into view before measuring.
        bounds = self.page.evaluate("""async () => {
            await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
            const box = n => {
                const {left, top, right, bottom} = n.getBoundingClientRect();
                return {left, top, right, bottom};
            };
            const list = document.getElementById('runs'), area = box(list);
            const left = area.left + list.clientLeft, top = area.top + list.clientTop;
            const root = document.documentElement;
            const visible = {left: Math.max(0, left), top: Math.max(0, top),
                right: Math.min(root.clientWidth, left + list.clientWidth),
                bottom: Math.min(root.clientHeight, top + list.clientHeight)};
            const panel = document.getElementById('queueReplay');
            const elements = [panel, ...panel.querySelectorAll('[id]')];
            return {width: innerWidth, height: innerHeight, focus: document.activeElement.id,
                visible, boxes: Object.fromEntries(elements.map(n => [n.id, box(n)]))};
        }""")
        require(bounds["focus"] == focus, f"Replay focus moved: {bounds}")
        view = bounds["visible"]
        for key, rect in bounds["boxes"].items():
            if short and key != focus:
                continue
            require(view["left"] - 1 <= rect["left"] < rect["right"] <= view["right"] + 1 and
                    view["top"] - 1 <= rect["top"] < rect["bottom"] <= view["bottom"] + 1,
                    f"Replay control clipped: {key} {bounds}")
        self.confirmations.append(bounds)

    def geometry(self, name):
        for width in (320, 390, 1360):
            self.page.set_viewport_size(dict(width=width, height=900))
            if name == "confirmation":
                self.confirmation_bounds("queueReplayCommit")
                if self.observer.out:
                    self.page.screenshot(path=str(self.observer.out / f"confirmation-viewport-{width}.png"))
            require(self.page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
                ['runs','queueReplay','runResult'].every(id => {
                  const n = document.getElementById(id);
                  return !n || n.hidden || n.scrollWidth <= n.clientWidth + 1;
                })"""), f"Horizontal overflow in {name} at {width}")
            if width != 390:
                self._capture(name + "-" + str(width))

    def replay(self, original, pause, lose=False):
        row = self._row(original["id"])
        receipt = original["receiptSha256"]
        self.expect(row).to_have_attribute("data-receipt", receipt, timeout=15000)
        button = row.locator('[data-action="replay"]')
        before = len(self.commands)
        if lose:
            self.page.set_viewport_size(dict(width=320, height=900))
        button.click()
        self.expect(row.locator("#queueReplayTitle")).to_contain_text(original["id"])
        self.expect(row.locator("#queueReplayReceipt")).to_have_text(receipt)
        if lose:
            self.confirmation_bounds("queueReplayPaused")
            self.page.set_viewport_size(dict(width=320, height=300))
            for control in ("queueReplayPaused", "queueReplayCommit", "queueReplayCancel"):
                if control != "queueReplayPaused":
                    self.page.keyboard.press("Tab")
                self.confirmation_bounds(control, short=True)
        row.locator("#queueReplayCancel").click()
        self.expect(self.page.locator("#queueReplay")).to_have_count(0)
        require(len(self.commands) == before, "Declining a replay sent a command")
        if lose:
            self.expect(button).to_be_focused()
            self.page.set_viewport_size(dict(width=1360, height=900))
        button.click()
        row.locator("#queueReplayPaused").set_checked(pause)
        if lose:
            self.expect(row.locator("#queueReplayPaused")).to_be_focused()
            self.page.keyboard.press("Tab")
            self.geometry("confirmation")
        expected = command("replay", replayOf=original["id"], originalReceiptSha256=receipt, paused=pause)
        commit = row.locator("#queueReplayCommit")
        if lose:
            self.drop = dict(expected, queue=self.session.api()["queue"])
            with self.page.expect_response(lambda r: r.request.method == "POST" and r.url == self.url) as reply:
                commit.click()
            require(reply.value.status == 503 and self.lost and self.lost[1] == 200 and self.lost[2]["ok"],
                    "Did not lose the acknowledgement of a successful replay")
            body, _, accepted = self.lost
            self.expect(self.page.locator("#retryCommand")).to_be_visible()
            self.page.reload()
            retry = self.page.locator("#retryCommand")
            self.expect(retry).to_be_enabled()
            self.expect(self.page.locator("#commandNote")).to_contain_text(original["id"])
            require(self.commands[before:] == [body], "Automatic redelivery after reload")
            repeated, actual = self._click(retry, body)
            require(repeated == body and actual == accepted and self.commands[before:] == [body, body],
                    "Redelivery changed the approved command or run")
        else:
            body, actual = self._click(commit, expected)
        key = actual["id"]
        require(key != original["id"] and actual == dict(ok=True, id=key), "Replay reused the primary ID")
        self.expect(self._row(key)).to_have_attribute("data-replay-of", original["id"], timeout=15000)
        return key

    def reject_altered(self, key, altered):
        self.incomplete = (self.url + f"/{key}/result", altered)
        self._row(key).locator('[data-action="result"]').click()
        self.expect(self.page.locator("#resultNote")).to_contain_text("Данные не прошли сверку")
        self.expect(self.page.locator("#runResult")).to_be_hidden()
        self.check()

    def completed(self, original, key):
        test = self.session
        run = test.wait(key, "completed")
        row = self._row(key)
        self.expect(row).to_have_attribute("data-comparison", "match", timeout=15000)
        self.expect(row.locator('[data-action="replay"]')).to_be_hidden()
        result = test.api(suffix=f"/{key}/result")
        folder, source = test.run_dir(key), test.run_dir(original["id"])
        digest = sha(folder / "receipt.json")
        require(digest != original["receiptSha256"] and sha(source / "receipt.json") == original["receiptSha256"],
                "Primary receipt changed or replay borrowed its receipt")
        for actual in (run, result):
            require(actual["id"] == key and actual["receiptSha256"] == digest
                    and actual["replayOf"] == original["id"] and actual["comparison"] == "match"
                    and actual["firstDifference"] == "" and actual["originalReceiptSha256"] == original["receiptSha256"]
                    and actual.get("mode") == original.get("mode") and "initiatedBy" not in actual,
                    "Unverified replay identity or comparison")
        trace = folder / "output/trace.bin"
        require(trace.stat().st_size == 3200*9*8 and trace.read_bytes() == (source / "output/trace.bin").read_bytes(),
                "Replay differs from the original nine-field trace")
        self.reject_altered(key, dict(result, receiptSha256=original["receiptSha256"]))
        self.reject_altered(key, dict(result, originalReceiptSha256="0"*64))
        self.reject_altered(key, dict(result, comparison="different", firstDifference="different source"))
        scheduled = "mode" in original
        if scheduled:
            primary = test.api(suffix=f"/{original['id']}/result")
            require(result["changes"] == [dict(change, actor="replay", runId=key) for change in primary["changes"]],
                    "Replay lost the order, actor or identity of an applied command")
            altered = deepcopy(result)
            altered["changes"][0]["actor"] = "browser"
            self.reject_altered(key, altered)
            # Includes a response with the last equal-value assignment omitted.
            inspect(self, key, result)
        else:
            require("changes" not in result, "Fixed replay exposed a schedule")
            row.locator('[data-action="result"]').click()
        panel = self.page.locator("#runResult")
        self.expect(panel).to_be_visible()
        for attr, value in (("run-id", key), ("replay-of", original["id"]), ("comparison", "match"),
                            ("original-receipt", original["receiptSha256"]), ("receipt", digest)):
            self.expect(panel).to_have_attribute("data-"+attr, value)
        self.expect(panel.locator("#runComparison")).to_contain_text(original["id"])
        self.expect(panel.locator("#runComparison")).to_contain_text("совпали")
        self.expect(panel.locator("#runMatch")).to_have_attribute("data-match", str(not scheduled).lower())
        panel.locator("#runReceipts summary").click()
        self.expect(panel.locator("#runReceipt")).to_have_text(digest)
        self.expect(panel.locator("#runOriginalReceipt")).to_have_text(original["receiptSha256"])
        self.geometry("interactive" if scheduled else "fixed")
        return dict(id=key, replayOf=original["id"], traceSha256=sha(trace), receiptSha256=digest,
                    originalReceiptSha256=original["receiptSha256"], comparison="match", matchesArchive=not scheduled)

    def cancel_after_loss(self, primary):
        key = self.replay(primary, pause=True)
        paused(self.session, key, len(PILOT))
        row = self._row(key)
        self.expect(row).to_have_attribute("data-state", "paused", timeout=15000)
        # Only the list seen in this tab is altered. The cancellation still
        # reaches the real worker, and the original files remain intact.
        self.mask = self.session.api()
        original, = [r for r in self.mask["runs"] if r["id"] == primary["id"]]
        original.update(state="failed", diagnostic="result_unavailable")
        original.pop("receiptSha256")
        try:
            self.page.locator("#refreshRuns").click()
            self.expect(self._row(primary["id"])).to_have_attribute("data-state", "failed")
            self.expect(self._row(primary["id"]).locator('[data-action="replay"]')).to_be_hidden()
            self.expect(self.page.locator("#runResult")).to_be_hidden()
            self.expect(row.locator(".runReplayStatus")).to_contain_text("Сравнение недоступно")
            self.expect(row.locator('[data-action="cancel"]')).to_be_enabled()
            self._capture("primary-unavailable")
        finally:
            self.mask = None
        self._click(row.locator('[data-action="cancel"]'), command("cancel", id=key))
        stopped = self.session.wait(key, "cancelled")
        require(stopped["comparison"] == "unavailable" and not stopped["firstDifference"]
                and "receiptSha256" not in stopped and stopped["applied"] == stopped["ticks"] == 0,
                "A cancelled replay exposed a completed comparison")
        self.expect(row).to_have_attribute("data-state", "cancelled", timeout=15000)
        self.expect(row.locator('[data-action="result"]')).to_be_hidden()
        return key


def exercise(browser, test):
    page, expect = browser.page, browser.expect
    page.locator("#startInteractive").check()
    _, reply = browser._click(page.locator("#submitRun"), interactive())
    first = reply["id"]
    paused(test, first, 0)
    for count, (tick, value) in enumerate(PILOT, 1):
        add(browser, first, tick, value, count)
    browser.resume(first)
    verify(test, first, [stimulate(first, tick, value) for tick, value in PILOT], "completed")
    primary = test.find(first)
    key = browser.replay(primary, pause=True, lose=True)
    require(len(test.api()["runs"]) == 2, "Lost acknowledgement duplicated the replay")
    paused(test, key, 4)
    row = browser._row(key)
    for attr, value in (("state", "paused"), ("scheduled", "4"), ("confirmed", "4"),
                        ("applied", "0"), ("comparison", "pending")):
        expect(row).to_have_attribute("data-"+attr, value, timeout=15000)
    expect(row.locator(".stimulusForm")).to_have_count(0)
    expect(row.locator('[data-action="replay"]')).to_be_hidden()
    browser._capture("replay-paused")
    browser.resume(key)
    plan = browser.completed(primary, key)
    cancelled = browser.cancel_after_loss(primary)
    page.locator("#startInteractive").uncheck()
    page.locator("#startPaused").uncheck()
    _, reply = browser._click(page.locator("#submitRun"), submit())
    fixed = test.wait(reply["id"], "completed")
    test.verify(fixed["id"])
    repeated = browser.replay(fixed, pause=False)
    direct = browser.completed(fixed, repeated)
    expected = {first, key, cancelled, fixed["id"], repeated}
    require(len(expected) == 5 and {r["id"] for r in test.api()["runs"]} == expected,
            "Unexpected runs in the isolated workspace")
    require({p.name: sha(p) for p in test.project.iterdir()} == test.before, "Input project changed")
    browser.check()
    return dict(status="passed", interactive=plan, fixed=direct, cancelled=cancelled,
                checks=["explicit confirmation", "receipt-bound replay", "lost reply and reload",
                        "same command, one run", "read-only schedule", "actor and journal",
                        "invalid receipt and comparison", "archive and primary verdicts",
                        "unavailable primary does not prevent cancellation", "binary equality",
                        "fixed replay without pause", "widths 320, 390, 1360"])


def main():
    args = arguments(browser=True)
    with session(args) as test, ExitStack() as stack:
        browser = QueueBrowser(stack, args, test)
        report = exercise(browser, test)
        report.update(browser=args.browser, commands=browser.commands, confirmations=browser.confirmations)
        text = json.dumps(report, indent=2)
        if args.out:
            (args.out / "queue-replay.json").write_text(text + "\n", encoding="utf-8")
            for row in test.api()["runs"]:
                folder = test.run_dir(row["id"])
                for name in ("approval.json", "binding.json", "request.json", "receipt.json", "inputs.json",
                             "output/manifest.json", "output/schedule.json", "output/trace.bin"):
                    if (folder / name).is_file():
                        destination = args.out / row["id"] / name
                        destination.parent.mkdir(exist_ok=True, parents=True)
                        shutil.copyfile(folder / name, destination)
                        require(sha(destination) == sha(folder / name), "Export changed " + name)
        print(text)


if __name__ == "__main__":
    main()
