"""Follow the Fig5 D/E practice from the course to a live local queue and both replays."""
from contextlib import ExitStack
import json

from playwright.sync_api import expect

from browser_instances import BrowserObserver
from dispatch_integration import arguments, read, require, session, sha
from fig5_pairs import EXPERIMENT, result
from fig5_signals import ROW, read_archive
from native_browser import NativeBrowser
from queue_replay import frozen, replay
from schedule_clients import add
from schedule_delivery import interactive, paused
from worker_interactive import FILES, compact, same, sha as digest


class Practice(NativeBrowser):
    def __init__(self, stack, args, test):
        # Reuse the queue's request allowlist and real POST acknowledgements,
        # but enter through the course, not NativeBrowser's direct #control URL.
        self.observer = BrowserObserver(stack, args.browser, args.out)
        self.page, self.session, self.expect = self.observer.page, test, expect
        self.inspection = self.allowed = self.incomplete = None
        self.page.route("**/*", self._route)
        self.page.goto(test.url + "#course")
        self.page.locator("#courseSignals").click()
        expect(self.page.locator("#signalLab")).to_be_visible()
        # At each event the nearest end-of-tick sample belongs to the previous tick.
        # Test both scales and a second click when the cursor can overlap the event.
        for view in ("all", "first", "second"):
            self.page.locator("#signalView").select_option(view)
            for i, window in enumerate(("first", "second")):
                if view not in ("all", window):
                    continue
                for tick, model in ((817+1600*i, "csnm"), (820+1600*i, "iaf")):
                    diamond = self.page.locator(f'#signalPlot path[data-tick="{tick}"]')
                    for _ in range(2):
                        diamond.click()
                        expect(self.page.locator("#signalTick")).to_have_value(str(tick))
                        expect(self.page.locator("#" + model + "Marker")).to_have_text("1")
        self.page.locator("#signalsCourse").click()
        expect(self.page.locator("#courseControl")).to_have_attribute("href", "#control")
        self.page.locator("#courseControl").click()
        expect(self.page).to_have_url(test.url + "#control")
        expect(self.page.locator("#connection")).to_have_attribute("data-state", "online", timeout=15000)
        expect(self.page.locator("#runs > li")).to_have_count(0)
        self.queue = test.api()["queue"]
        files = [dict(path=n, bytes=(test.project / n).stat().st_size, sha256=sha(test.project / n)) for n in FILES]
        self.initial = dict(experiment=EXPERIMENT, publication="neuron:publication:2022", engineSha256=sha(test.console),
                            snapshotSha256=digest(compact(dict(version=1, files=files))))
        self.reference = list(ROW.iter_unpack(read_archive(test.portal.parent / "data/Fig5.dat")))
        # fig5_pairs.result writes the full independently retrieved HTTP data here.
        self.private = test.home.parent
        (self.private / "http").mkdir()

    def submit(self, tick):
        self.page.locator("#startInteractive").check()
        expect(self.page.locator("#startPaused")).to_be_checked()
        _, reply = self._click(self.page.locator("#submitRun"), interactive())
        key = reply["id"]
        paused(self.session, key, 0)
        expect(self._row(key)).to_have_attribute("data-state", "paused", timeout=15000)
        add(self, key, tick, .5, 1)
        paused(self.session, key, 1)
        self.resume(key)
        return key

    def repeat(self, original):
        row = self._row(original["id"])
        row.locator('[data-action="replay"]').click()
        expect(row.locator("#queueReplayTitle")).to_contain_text(original["id"])
        expect(row.locator("#queueReplayReceipt")).to_have_text(original["receiptSha256"])
        row.locator("#queueReplayPaused").uncheck()
        _, reply = self._click(row.locator("#queueReplayCommit"), replay(self.queue, original))
        require(reply["id"] != original["id"], "Replay reused the primary run ID")
        return reply["id"]

    def show(self, name, key, original=None):
        # This checks all 3,200 rows against the trace, the archived pulses,
        # the receipt, the journal and, for a replay, the original approval.
        data = result(self.session, self.private, name, key, self.initial, self.reference, original)
        row = self._row(key)
        expect(row).to_have_attribute("data-state", "completed", timeout=30000)
        expect(row).to_have_attribute("data-applied", "1")
        with self.page.expect_response(self.session.url + f"api/runs/{key}/result") as response:
            row.locator('[data-action="result"]').click()
        require(response.value.status == 200 and
                response.value.json() == read(self.private / "http" / (key + ".json")),
                f"Browser received a different result for {key}")
        panel = self.page.locator("#runResult")
        expect(panel).to_be_visible()
        expect(panel).to_have_attribute("data-run-id", key)
        expect(panel).to_have_attribute("data-receipt", data["row"]["receiptSha256"])
        expect(panel.locator("#runMatch")).to_have_attribute("data-match", str(name == "E").lower())
        if original:
            expect(panel).to_have_attribute("data-replay-of", original["row"]["id"])
            expect(panel).to_have_attribute("data-original-receipt", original["row"]["receiptSha256"])
            expect(panel).to_have_attribute("data-comparison", "match")
            expect(panel.locator("#runComparison")).to_contain_text("совпали")
            require(data["trace"] == original["trace"], f"{name}: replay changed binary samples")
        else:
            expect(panel.locator("#runComparison")).to_be_hidden()
        return data


def readings(page, name, data, tick, repeated, out):
    panel = page.locator("#runResult")
    entry = panel.locator("#runChanges > li")
    expect(entry).to_have_count(1)
    actor = "replay" if repeated else "browser"
    for field, value in (("actor", actor), ("tick", str(tick)), ("order", "0"),
                         ("command-id", "1"), ("previous", "1"), ("accepted", "0.5")):
        expect(entry).to_have_attribute("data-" + field, value)
    expect(entry.locator("strong")).to_have_text("1 → 0,5")
    cursor = panel.locator("#runCursor")

    def selection(index, signal, csnm=0, iaf=0):
        sample = data["rows"][index]
        same(f"trace at {index}", (signal, csnm, iaf), (sample[8], sample[3], sample[6]))
        expect(cursor).to_have_value(str(index))
        for field, value in (("runTick", index), ("runSignal", signal),
                             ("runCsnmMarker", csnm), ("runIafMarker", iaf)):
            label = panel.locator("#" + field)
            expect(label).to_be_visible()
            expect(label).to_have_text(str(value).replace(".", ","))
        expect(panel.locator("#runMoment")).to_have_text(f"{(index + 1) / 8:.3f} мс".replace(".", ","))

    entry.locator("button").click()
    expect(cursor).to_be_focused()
    height = .5 if name == "D" else 1
    selection(tick, height)
    for _ in range(tick - 2399):
        cursor.press("ArrowLeft")
    signals = {}
    for index in range(2399, 2409):
        if index != 2399:
            cursor.press("ArrowRight")
        signal = height if 2400 <= index < 2408 else 0
        selection(index, signal)
        signals[str(index)] = signal

    markers = [(817, "CSNM"), (820, "IaF")]
    if name == "E":
        markers.extend([(2417, "CSNM"), (2420, "IaF")])
    actual = [(i, model) for i, row in enumerate(data["rows"]) for model, column in (("CSNM", 3), ("IaF", 6))
              if row[column] == 1]
    same("recorded discharges", markers, actual)
    panel.locator("#runEventPanel summary").click()
    events = panel.locator("#runEvents > li")
    expect(events).to_have_count(len(markers))
    discharges = []
    for order, (index, model) in enumerate(markers):
        item = events.nth(order)
        expect(item).to_have_attribute("data-model", model)
        expect(item).to_have_attribute("data-tick", str(index))
        button = item.locator("button")
        sample = data["rows"][index]
        ms = (sample[0] + sample[4 if model == "CSNM" else 7]) * 1000
        expect(button).to_contain_text(model)
        expect(button).to_contain_text(f"{ms:.6f} мс".replace(".", ","))
        expect(button).to_contain_text(f"такт {index}")
        button.click()
        selection(index, 0, int(model == "CSNM"), int(model == "IaF"))
        discharges.append(dict(model=model, tick=index, timeMs=ms))
        cursor.press("ArrowRight")
        selection(index + 1, 0)
    if out:
        # Keep the second pulse and the full event list visible in the same capture.
        entry.locator("button").click()
        selection(tick, height)
        panel.screenshot(path=str(out / f"{name}-{'replay' if repeated else 'primary'}.png"))
    if repeated:
        original = page.viewport_size
        page.set_viewport_size(dict(width=320, height=650))
        expect(events.first).to_be_visible()
        require(page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
                [...document.querySelectorAll('#runEvents button, #runHint, #runEventPanel summary')].every(e => {
                    const b = e.getBoundingClientRect();
                    return b.width && b.left >= 0 && b.right <= innerWidth + 1 && e.scrollWidth <= e.clientWidth+1;
                })"""), "Practice controls do not fit at 320 pixels")
        if out:
            panel.screenshot(path=str(out / f"{name}-compact.png"))
        page.set_viewport_size(original)
    info = data["info"]
    return dict(id=info["id"], receiptSha256=info["receiptSha256"], traceSha256=info["traceSha256"],
                matchesArchive=info["matchesArchive"], actor=actor, changeTick=tick, signals=signals,
                events=discharges, **({k: info[k] for k in ("replayOf", "comparison")} if repeated else {}))


def exercise(browser, args):
    s = browser.session
    cases, keys = {}, set()
    for name, tick in (("D", 2400), ("E", 2401)):
        key = browser.submit(tick)
        primary = browser.show(name, key)
        before = frozen(s.run_dir(key))
        first = readings(browser.page, name, primary, tick, False, args.out)
        repeated = browser.repeat(primary["row"])
        second = browser.show(name, repeated, primary)
        cases[name] = dict(primary=first, replay=readings(browser.page, name, second, tick, True, args.out))
        same("primary unchanged", before, frozen(s.run_dir(key)))
        keys.update((key, repeated))
    browser.page.locator("nav a[href='#course']").click()
    for skill in ("skillMeasure", "skillInterpret", "skillPulse", "skillEvent", "skillPeak", "skillClaim"):
        expect(browser.page.locator("#" + skill)).to_have_text("Ещё не проверено")
    rows = s.api()["runs"]
    require(len(keys) == len(rows) == 4 and keys == {r["id"] for r in rows}, "Unexpected practice runs")
    same("unchanged Fig5", s.before, {p.name: sha(p) for p in s.project.iterdir()})
    browser.check()
    return dict(status="passed", browser=args.browser, cases=cases)


if __name__ == "__main__":
    options = arguments(browser=True)
    if options.out:
        require(options.project.resolve() not in options.out.resolve().parents, "Choose an output folder outside Fig5")
    with session(options) as test, ExitStack() as stack:
        report = exercise(Practice(stack, options, test), options)
    text = json.dumps(report, indent=2, allow_nan=False)
    if options.out:
        (options.out / "fig5-practice.json").write_text(text + "\n", encoding="utf-8")
    print(text)
