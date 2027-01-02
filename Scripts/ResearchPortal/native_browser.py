"""Use the browser alongside the native Designer queue controls."""
from designer_integration import edit, valid_uuid
from dispatch_integration import command, require, submit


class NativeBrowser:
    def __init__(self, stack, args, session):
        from playwright.sync_api import expect
        from browser_instances import BrowserObserver

        self.observer = BrowserObserver(stack, args.browser, args.out)
        self.page = self.observer.page
        self.session = session
        self.expect = expect
        self.inspection = self.allowed = self.incomplete = None
        self.page.route("**/*", self._route)
        self.page.goto(session.url + "#control")

    def _route(self, route):
        request = route.request
        url = self.session.url
        if request.method == "GET" and request.url.startswith(url):
            if self.incomplete and request.url == self.incomplete[0]:
                _, altered = self.incomplete
                self.incomplete = None
                return route.fulfill(status=200, json=altered)
            return route.continue_()
        if request.method == "POST" and request.url in (url + "api/designer", url + "api/runs"):
            body = request.post_data_json
            if self.inspection and request.url == url + "api/designer" and body == self.inspection:
                return route.continue_()
            if self.allowed and request.url == self.allowed[0]:
                token = body.get("command")
                if valid_uuid(token) and body == dict(self.allowed[1], command=token):
                    self.allowed = None
                    return route.continue_()
        self.observer.failures.append(f"Unexpected {request.method} {request.url} {request.post_data}")
        return route.abort()

    def check(self):
        require(not self.observer.failures, str(self.observer.failures))
        require(self.allowed is None and self.incomplete is None, "Browser action not observed")

    def _capture(self, phase):
        self.observer.visits += 1
        if self.observer.out:
            path = self.observer.out / f"browser-{self.observer.visits:02}-{phase}.png"
            self.page.screenshot(path=str(path), full_page=True)
        self.check()

    def _click(self, button, expected):
        url = self.session.url + ("api/designer" if expected["action"] == "edit" else "api/runs")
        if url.endswith("/api/runs"):
            expected = dict(expected, queue=self.session.api()["queue"])
        self.allowed = (url, expected)
        with self.page.expect_response(lambda r: r.request.method == "POST" and r.url == url
                                       and r.request.post_data_json["action"] == expected["action"]) as result:
            button.click()
        response = result.value
        self.check()
        require(response.status == 200, f"Browser {expected['action']} returned HTTP {response.status}")
        body, reply = response.request.post_data_json, response.json()
        require(reply["ok"] is True, f"Missing browser acknowledgement for {body}")
        return body, reply

    def edit(self, state, value):
        key = state["id"]
        self.inspection = {"action": "inspect", "id": key}
        self.page.locator(f'#instances > li[data-instance-id="{key}"] [data-action="inspect"]').click()
        panel = self.page.locator("#designerPanel")
        self.expect(panel).to_have_attribute("data-revision", state["revision"])
        self.expect(panel).to_have_attribute("data-pid", state["pid"])
        self.expect(panel).to_have_attribute("data-channel", state["channels"][0]["channel"])
        panel.locator("#designerValue").fill(str(value).replace(".", ","))
        body, reply = self._click(panel.locator("#designerApply"), edit(state, value))
        self.expect(panel).to_have_attribute("data-state", "applied")
        self.expect(panel).to_have_attribute("data-revision", reply["revision"])
        self.expect(panel.locator("#designerCurrent")).to_have_attribute("data-value", f"{value:g}")
        self._capture("edit")
        panel.locator("#designerClose").click()
        self.inspection = None
        return body, reply

    def _row(self, key):
        return self.page.locator(f'#runs > li[data-run-id="{key}"]')

    def _origin(self, node, source, selector):
        self.expect(node).to_have_attribute("data-initiated-by", "window")
        self.expect(node).to_have_attribute("data-experiment", "project:variant:Fig5")
        for field in ("revision", "command"):
            self.expect(node).to_have_attribute("data-" + field, source[field])
        self.expect(node).to_have_attribute("data-amplitude", f"{source['amplitude']:g}")
        label = node.locator(selector)
        self.expect(label).to_be_visible()
        self.expect(label).to_contain_text("Запуск из окна Проектировщика")
        self.expect(label).to_contain_text("PID " + source["pid"])

    def observe(self, key, source, state="paused"):
        # A row displayed before a dispatcher restart can have the same state.
        # Wait for a fresh successful list response in this very tab.
        url = self.session.url + "api/runs"
        # The previous poll can finish between installing the listener and
        # clicking Refresh. Its snapshot may predate the native submission.
        # Drain pending request events and follow only newly started reads.
        button = self.page.locator("#refreshRuns")
        button.focus()
        started = set()

        def remember(request):
            if request.method == "GET" and request.url == url:
                started.add(request)

        self.page.on("request", remember)
        try:
            with self.page.expect_event("requestfinished", predicate=lambda req: req in started) as listing:
                button.click()
            response = listing.value.response()
        finally:
            self.page.remove_listener("request", remember)
        require(response is not None and response.status == 200, f"Queue refresh failed for run {key}")
        body = response.json()
        rows = [r for r in body["runs"] if r["id"] == key]
        require(body["ok"] and len(rows) == 1 and rows[0].get("initiatedBy") == "window" and
                rows[0].get("source") == source and rows[0].get("state") == state,
                f"Unexpected queue origin or state for run {key}: {len(rows)} matches, "
                f"initiator, state and matching source: "
                f"{[(r.get('initiatedBy'), r.get('state'), r.get('source') == source) for r in rows]}")
        row = self._row(key)
        self.expect(row).to_have_attribute("data-state", state, timeout=30000)
        self._origin(row, source, ".runSource")
        self._capture(state)

    def resume(self, key):
        _, reply = self._click(self._row(key).locator('[data-action="resume"]'), command("resume", id=key))
        require(reply == {"ok": True, "id": key}, "Wrong run resumed")

    def result(self, key, source):
        self.observe(key, source, "completed")
        suffix = f"/{key}/result"
        url = self.session.url + "api/runs" + suffix
        button = self._row(key).locator('[data-action="result"]')
        panel = self.page.locator("#runResult")
        # Remove only the initiator from a real response. This is a valid
        # legacy browser result, but cannot belong to this window submission.
        altered = self.session.api(suffix=suffix).copy()
        require(altered.pop("initiatedBy") == "window" and altered["source"] == source,
                "Result does not identify the originating window")
        self.incomplete = (url, altered)
        button.click()
        self.expect(self.page.locator("#resultNote")).to_contain_text("Данные не прошли сверку")
        self.expect(panel).to_be_hidden()
        self.check()
        with self.page.expect_response(url) as result:
            button.click()
        data = result.value.json()
        require(result.value.status == 200 and data["initiatedBy"] == "window" and data["source"] == source,
                "Live result changed origin")
        self.expect(panel).to_be_visible()
        self.expect(panel).to_have_attribute("data-run-id", key)
        self._origin(panel, source, "#runSource")
        self.expect(panel.locator("#runScope")).to_be_visible()
        self._capture("result")

    def submit_paused(self):
        self.page.locator("#startPaused").check()
        _, reply = self._click(self.page.locator("#submitRun"), submit(paused=True))
        key = reply["id"]
        row = self._row(key)
        self.expect(row).to_have_attribute("data-state", "paused", timeout=30000)
        self.expect(row).to_have_attribute("data-initiated-by", "browser")
        self.expect(row).to_have_attribute("data-experiment", "neuron:variant:Fig5")
        self.expect(row.locator(".runSource")).to_contain_text("Исходный Fig5")
        self._capture("published")
        return key
