"""Drive the real local queue through a disposable browser profile."""
import json
from playwright.sync_api import expect, sync_playwright

from dispatch_integration import arguments, require, session, stop


def exercise(s, options):
    with sync_playwright() as pw:
        browser = getattr(pw, options.browser).launch(headless=True)
        context = browser.new_context(locale="ru-RU", viewport={"width": 1360, "height": 850})
        failures, submitted = [], []
        queue = s.api()["queue"]

        def intercept(route):
            request = route.request
            if not request.url.startswith(s.url):
                failures.append(request.url)
                route.abort()
                return
            if request.method == "POST":
                body = request.post_data_json
                if body.get("queue") != queue:
                    failures.append("Unbound browser command")
                    route.abort()
                    return
                if body["action"] == "submit":
                    submitted.append(body)
                    if len(submitted) == 1:
                        # Commit once but hide the acknowledgement from the tab.
                        reply = route.fetch()
                        require(reply.status == 200 and reply.json()["ok"], "First submit failed")
                        route.fulfill(status=503, content_type="application/json",
                                      body='{"ok":false,"error":"dispatcher_unavailable"}')
                        return
            route.continue_()

        context.route("**/*", intercept)

        def new_tab():
            tab = context.new_page()
            tab.on("pageerror", lambda exc: failures.append(str(exc)))
            tab.set_default_timeout(12000)
            tab.goto(s.url + "#control")
            expect(tab.locator("#connection")).to_have_attribute("data-state", "online", timeout=10000)
            return tab

        page = new_tab()
        page.locator("#startPaused").check()
        page.locator("#submitRun").click()
        expect(page.locator("#retryCommand")).to_be_visible(timeout=10000)
        page.reload()
        expect(page.locator("#retryCommand")).to_be_enabled(timeout=10000)
        page.locator("#retryCommand").click()
        expect(page.locator("#retryCommand")).to_be_hidden(timeout=10000)
        first = page.locator("#runs li").first
        expect(first).to_have_attribute("data-state", "paused", timeout=30000)
        run_id = first.get_attribute("data-run-id")
        require(submitted[0] == submitted[1] and len(s.api()["runs"]) == 1, "Ambiguous delivery duplicated run")
        # A retry recorded for another workspace or a pre-upgrade tab must
        # never be rebound to the current queue, even with a valid command.
        legacy = dict(submitted[0])
        del legacy["queue"]
        foreign = ("0" if queue[0] != "0" else "1") + queue[1:]
        for pending in (legacy, dict(legacy, queue=foreign)):
            page.evaluate("data => sessionStorage.setItem('NeuroModeler.dispatch.pending.v1', JSON.stringify(data))",
                          pending)
            page.reload()
            expect(page.locator("#runs")).to_have_attribute("data-queue", queue)
            expect(page.locator("#retryCommand")).to_be_disabled()
            expect(page.locator("#submitRun")).to_be_disabled()
            page.locator("#discardCommand").click()
            expect(page.locator("#submitRun")).to_be_enabled()
            require(len(submitted) == 2 and len(s.api()["runs"]) == 1, "Discard sent a command")
        marker = s.run_dir(run_id) / "started"
        worker = marker.read_bytes()
        page.close()

        page = new_tab()
        first = page.locator("#runs li").first
        expect(first).to_have_attribute("data-run-id", run_id)
        stop(s.manager)
        page.locator("#refreshRuns").click()
        expect(page.locator("#connection")).to_have_attribute("data-state", "offline")
        expect(page.locator("#submitRun")).to_be_disabled()
        s.start_manager()
        expect(page.locator("#connection")).to_have_attribute("data-state", "online", timeout=15000)
        expect(first).to_have_attribute("data-state", "paused")
        require(marker.read_bytes() == worker, "The dispatcher replaced the running process")
        page.locator("#startPaused").uncheck()
        page.locator("#submitRun").click()
        other = page.locator("#runs li").nth(1)
        expect(other).to_have_attribute("data-state", "queued")
        other.locator("[data-action=cancel]").click()
        expect(other).to_have_attribute("data-state", "cancelled")
        first.locator("[data-action=resume]").click()
        expect(first).to_have_attribute("data-state", "completed", timeout=30000)
        first.locator("[data-action=result]").click()
        expect(page.locator("#runResult")).to_be_visible()
        expect(page.locator("#runResult")).to_have_attribute("data-run-id", run_id)
        expect(page.locator("#peakCsnm strong")).to_have_text("114,250 мс")
        expect(page.locator("#peakIaf strong")).to_have_text("115,625 мс")
        expect(page.locator("#runMatch")).to_have_attribute("data-match", "true")
        expect(page.locator("#runDelay")).to_have_text("1,375 мс")
        page.locator("#peakIaf").click()
        expect(page.locator("#runMoment")).to_have_text("115,625 мс")
        page.locator("#runCursor").press("ArrowLeft")
        expect(page.locator("#runMoment")).to_have_text("115,500 мс")
        page.locator("#peakCsnm").click()
        expect(page.locator("#runPlot .signal")).to_have_count(2)
        jump = page.get_by_label("Номер такта", exact=True)
        cursor = page.locator("#runCursor")
        page.locator('[data-run-zoom="detail"]').click()
        jump.fill("900")
        jump.press("Enter")
        expect(cursor).to_be_focused()
        expect(cursor).to_have_value("900")
        expect(page.locator('[data-run-zoom="detail"]')).to_have_attribute("aria-pressed", "true")
        for invalid in ("", "-1", "1.5", "1e2", "3200"):
            jump.fill(invalid)
            jump.press("Enter")
            expect(jump).to_have_attribute("aria-invalid", "true")
            expect(page.locator("#runJumpIssue")).to_be_visible()
            expect(cursor).to_have_value("900")
        for tick in (0, 3199, 2400, 800):
            jump.fill(str(tick))
            page.locator("#runResult form button[type=submit]").click()
            expect(page.locator("#runJumpIssue")).to_be_hidden()
            expect(page.locator("#runTick")).to_have_text(str(tick))
            expect(cursor).to_have_value(str(tick))
            expect(page.locator('[data-run-zoom="all"]')).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#runSignal")).to_have_text("1")
        cursor.press("ArrowLeft")
        expect(jump).to_have_value("799")
        expect(page.locator("#runSignal")).to_have_text("0")
        for width in (1360, 390, 320, 960):
            page.set_viewport_size(dict(width=width, height=850))
            page.wait_for_function(
                "() => {const e=document.getElementById('runPlot');return e.viewBox.baseVal.width===e.clientWidth}")
            require(page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                    f"Horizontal overflow at {width}")
            if options.out and width in (1360, 390):
                page.screenshot(path=str(options.out / f"{options.browser}-{width}.png"), full_page=True)
        page.locator("nav a[href='#fig5']").click()
        expect(page.locator("#count")).to_have_text("0 из 2")
        page.locator("nav a[href='#course']").click()
        expect(page.locator("#skillMeasure")).to_have_text("Ещё не проверено")
        require(len(s.api()["runs"]) == 2, "Navigation created an unrequested run")
        measured = s.verify(run_id)
        browser.close()
        require(not failures, str(failures))
        return {"status": "passed", "browser": options.browser, "live": measured,
                "same_command": True, "runs": 2, "viewports": [1360, 390, 320, 960]}


if __name__ == "__main__":
    options = arguments(browser=True)
    if options.out:
        options.out.mkdir(parents=True, exist_ok=False)
    with session(options) as test:
        print(json.dumps(exercise(test, options), indent=2))
