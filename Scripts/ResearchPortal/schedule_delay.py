"""Test delayed worker confirmation in a browser against a live Fig5 dispatcher."""
from contextlib import ExitStack
import json

from dispatch_integration import arguments, require, session, sha
from native_browser import NativeBrowser
from schedule_delivery import counters, interactive, paused, stimulate
from transfer_reference import expected, measure


class DelayedBrowser(NativeBrowser):
    delay = 0

    def _route(self, route):
        req = route.request
        if self.delay and req.method == "GET" and req.url == self.session.url + "api/runs":
            # Lag only the displayed acknowledgement. Never intercept writes or results.
            data = self.session.api()
            run, = data["runs"]
            if run["scheduled"] == self.delay and run["state"] == "paused":
                run["confirmed"] = self.delay - 1
            return route.fulfill(status=200, json=data)
        return super()._route(route)

    def verify_wait(self, key):
        row = self._row(key)
        count = self.delay
        self.expect(row).to_have_attribute("data-scheduled", str(count), timeout=15000)
        self.expect(row).to_have_attribute("data-confirmed", str(count - 1))
        self.expect(row.locator(".scheduleStatus")).to_contain_text("Дождитесь подтверждения")
        self.expect(row.locator(".stimulusForm")).to_be_hidden()
        self.expect(row.locator('[data-action="stimulate"]')).to_be_disabled()
        for action in ("resume", "cancel"):
            button = row.locator(f'[data-action="{action}"]')
            self.expect(button).to_be_visible()
            self.expect(button).to_be_disabled()
        paused(self.session, key, count)
        self.delay = 0
        self.expect(row).to_have_attribute("data-confirmed", str(count), timeout=15000)
        self.expect(row.locator('[data-action="resume"]')).to_be_enabled()
        self.expect(row.locator(".stimulusForm")).to_be_visible()
        self.check()


def exercise(args):
    with session(args) as s, ExitStack() as stack:
        key = s.api(interactive())["id"]
        paused(s, key, 0)
        browser = DelayedBrowser(stack, args, s)
        row = browser._row(key)
        plan = expected()["Fb"]
        first, second = plan["commands"]
        tick, level = row.locator(".stimulusTick"), row.locator(".stimulusAmplitude")
        tick.fill(str(second[0]))
        level.fill(str(second[1]))

        # A second client adds an earlier intervention while this tab has a draft.
        browser.delay = 1
        s.api(stimulate(key, *first))
        browser.verify_wait(key)
        browser.expect(tick).to_have_value(str(second[0]))
        browser.expect(level).to_have_value(str(second[1]))

        browser.delay = 2
        browser._click(row.locator('[data-action="stimulate"]'), stimulate(key, *second))
        browser.verify_wait(key)
        browser.expect(level).to_have_value("")
        browser.resume(key)
        require(counters(s.wait(key, "completed")) == (2, 2, 2), "Missing or duplicate command")
        result = s.api(suffix=f"/{key}/result")
        require([[int(c["completedTicks"]), c["accepted"]] for c in result["changes"]] == plan["commands"],
                "Unexpected intervention journal")
        stats = measure(result["data"]["samples"], plan)
        require(result["matchesArchive"] is plan["matchesArchive"], "Unexpected archive comparison")
        browser.expect(row).to_have_attribute("data-applied", "2", timeout=15000)
        browser.check()
        return dict(browser=args.browser, delayedCounts=[1, 2], ticks=result["data"]["rows"],
                    measured=stats, receipt=sha(s.run_dir(key) / "receipt.json"),
                    binaries={p.name: sha(p) for p in (args.portal, args.dispatcher, args.console)})


if __name__ == "__main__":
    print(json.dumps(exercise(arguments(browser=True)), indent=2))
