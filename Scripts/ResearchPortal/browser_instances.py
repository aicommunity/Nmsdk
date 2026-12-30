"""Observe the actual desktop processes in a disposable browser profile."""
from playwright.sync_api import expect, sync_playwright
from dispatch_integration import require


class BrowserObserver:
    def __init__(self, stack, browser_name, out):
        self.browser_name = browser_name
        self.out = out
        self.failures = []
        self.visits = 0
        if out:
            out.mkdir(parents=True, exist_ok=False)
        engine = stack.enter_context(sync_playwright())
        browser = getattr(engine, browser_name).launch(headless=True)
        stack.callback(browser.close)
        self.page = browser.new_page(locale="ru-RU", viewport={"width": 1360, "height": 850})
        self.page.set_default_timeout(12000)
        self.page.on("pageerror", lambda exc: self.failures.append(str(exc)))

    def __call__(self, session, known, stopped):
        page = self.page
        if not self.visits:
            def route(request):
                url = request.request.url
                if url.startswith(session.url) and request.request.method == "GET":
                    request.continue_()
                    return
                self.failures.append(url)
                request.abort()

            page.route("**/*", route)
            page.goto(session.url + "#control")
        self.visits += 1
        expect(page.locator("#instancePanel")).to_have_attribute("data-state", "ready", timeout=12000)
        for key, (process, scenario) in known.items():
            row = page.locator(f'#instances > li[data-instance-id="{key}"]')
            if stopped == key:
                current = page.locator(f'#instances > li[data-instance-id="{key}"][data-current="true"]')
                expect(current).to_have_count(0, timeout=10000)
                continue
            expect(row).to_have_attribute("data-pid", str(process.pid), timeout=10000)
            expect(row).to_have_attribute("data-current", "true", timeout=10000)
            expect(row).to_have_attribute("data-active", scenario)
            expect(row.locator(f'[data-scenario="{scenario}"][data-active="true"]')).to_have_count(1)
            if scenario == "designer":
                expect(row.locator(".projectLabel")).to_have_text("Fig5")
                expect(row.locator(".projectChannels")).to_contain_text("1")
            else:
                expect(row.locator(".instanceProject")).to_have_attribute("data-open", "false")
        expect(page.locator("#runs > li")).to_have_count(0)
        if self.visits in (1, 4):
            for width in (1360, 390, 320):
                page.set_viewport_size({"width":width,"height":850})
                require(page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                        f"Desktop list overflow at {width}")
                if self.out and width != 320:
                    name = f"{self.browser_name}-{self.visits:02}-{width}.png"
                    page.screenshot(path=str(self.out / name), full_page=True)
        require(not self.failures, str(self.failures))
