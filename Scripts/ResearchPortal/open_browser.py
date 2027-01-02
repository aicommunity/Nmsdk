"""Observe a new Designer window through the existing portal, using an isolated browser."""
from browser_instances import BrowserObserver
from designer_integration import valid_uuid
from desktop_integration import uint64
from dispatch_integration import require


class OpenBrowser:
    def __init__(self, stack, args, session):
        from playwright.sync_api import expect

        self.observer = BrowserObserver(stack, args.browser, args.out)
        self.page = self.observer.page
        self.expect = expect
        self.base = session.url
        self.commands = set()
        self.inspections = set()
        self.submission = self.intercepted = None
        self.allow_open = self.lose_reply = False
        self.unreadable = None
        self.page.route("**/*", self._route)
        self.page.goto(self.base + "#control")
        self.panel = self.page.locator("#openPanel")
        self.expect(self.panel).to_be_visible()

    def _route(self, route):
        req = route.request
        if req.method == "GET" and req.url.startswith(self.base):
            return route.continue_()
        if req.method == "POST" and req.url == self.base + "api/instances":
            body = req.post_data_json
            token = body.get("command")
            if body == dict(action="openStatus", command=token) and token in self.commands:
                if token == self.unreadable:
                    issue = "storage_failed" if self.lose_reply else "open_unavailable"
                    return route.fulfill(status=409, json=dict(ok=False, error=issue))
                return route.continue_()
            if self.allow_open and body == dict(action="openFig5", command=token) and valid_uuid(token) \
                    and token not in self.commands:
                self.commands.add(token)
                self.allow_open = False
                self.submission = body
                if self.lose_reply:
                    # Drop the response only after the actual dispatcher accepted
                    # the request. A second openFig5 is never allowed here.
                    response = route.fetch(max_redirects=0)
                    self.intercepted = response.status, response.json()
                    self.unreadable = token
                    return route.abort()
                return route.continue_()
        if req.method == "POST" and req.url == self.base + "api/designer":
            if any(req.post_data_json == dict(action="inspect", id=key) for key in self.inspections):
                return route.continue_()
        self.observer.failures.append(f"Unexpected {req.method} {req.url} {req.post_data}")
        return route.abort()

    def check(self):
        require(not self.observer.failures, str(self.observer.failures))
        require(not self.allow_open, "The confirmed command did not reach the portal")

    def _capture(self, phase):
        for width in (320, 390, 1360):
            self.page.set_viewport_size({"width": width, "height": 850})
            require(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                    f"Opening controls overflow at {width}")
            if self.observer.out and width != 320:
                self.observer.visits += 1
                name = f"open-{self.observer.visits:02}-{phase}-{width}.png"
                self.page.screenshot(path=str(self.observer.out / name), full_page=True)
        self.check()

    def _status(self, req, token):
        return req.method == "POST" and req.url == self.base + "api/instances" and \
            req.post_data_json == dict(action="openStatus", command=token)

    def open(self, lose_reply=False):
        self.panel.locator("#openNew").click()
        self.expect(self.panel.locator("#openConfirmation")).to_be_visible()
        self.panel.locator("#openBack").click()
        self.expect(self.panel.locator("#openConfirmation")).to_be_hidden()
        self.panel.locator("#openNew").click()
        self._capture("confirm")
        self.submission = self.intercepted = None
        self.allow_open, self.lose_reply = True, lose_reply
        self.panel.locator("#openCommit").click()
        if lose_reply:
            self.expect(self.panel).to_have_attribute("data-phase", "unknown")
            self.check()
            status, received = self.intercepted
            token = self.submission["command"]
            require(status == 200 and received["ok"] is True and received["command"] == token
                    and received["phase"] in ("starting", "ready"), "Opening was not accepted")
            self.expect(self.panel.locator("#openRetry")).to_be_hidden()
            # Keep the read fault active across reload, even if a scheduled
            # status check happened to arrive before the page navigated.
            with self.page.expect_response(lambda r: self._status(r.request, token)) as failed:
                self.page.reload()
            require(failed.value.status == 409 and failed.value.json() == dict(ok=False, error="storage_failed"),
                    "Missing transient status read failure")
            self.expect(self.panel).to_have_attribute("data-phase", "unknown")
            self.expect(self.panel.locator("#openCommand")).to_have_text(token)
            self.expect(self.panel.locator("#openNote")).to_contain_text("Не удалось прочитать запись")
            self.expect(self.panel.locator("#openNew")).to_be_disabled()
            self.expect(self.panel.locator("#openRetry")).to_be_hidden()
            self.expect(self.panel.locator("#openChoose")).to_be_hidden()
            self.expect(self.panel.locator("#openCheck")).to_be_enabled()
            self.check()
            self.unreadable = None
            with self.page.expect_response(lambda r: self._status(r.request, token)) as recovered:
                self.panel.locator("#openCheck").click()
            reply = recovered.value.json()
            require(recovered.value.status == 200 and reply.get("command") == token and reply.get("ok") is True
                    and reply.get("phase") in ("starting", "ready"), "Failed to recover the original opening")
        self.expect(self.panel).to_have_attribute("data-phase", "ready", timeout=90000)
        self.expect(self.panel.locator("#openNew")).to_be_enabled()
        self.check()
        token = self.submission["command"]
        self.expect(self.panel.locator("#openCommand")).to_have_text(token)
        self.expect(self.panel.locator("#openChoose")).to_be_enabled(timeout=15000)
        if not lose_reply:
            # Even a previously confirmed address cannot authorize selection
            # while the dispatcher cannot validate the original command.
            prior = (self.panel.get_attribute("data-instance-id"), self.panel.get_attribute("data-pid"))
            self.unreadable = token
            with self.page.expect_response(lambda r: self._status(r.request, token)) as unavailable:
                self.panel.locator("#openCheck").click()
            require(unavailable.value.status == 409 and unavailable.value.json() ==
                    dict(ok=False, error="open_unavailable"), "Missing failure after initial confirmation")
            self.expect(self.panel).to_have_attribute("data-phase", "unknown")
            self.expect(self.panel).to_have_attribute("data-instance-id", "")
            self.expect(self.panel.locator("#openNew")).to_be_disabled()
            self.expect(self.panel.locator("#openChoose")).to_be_hidden()
            self.expect(self.panel.locator("#openRetry")).to_be_hidden()
            self.unreadable = None
        with self.page.expect_response(lambda r: self._status(r.request, token)) as read:
            self.panel.locator("#openCheck").click()
        ready = read.value.json()
        require(read.value.status == 200 and ready["ok"] is True and uint64(ready["id"]) and uint64(ready["pid"])
                and ready == dict(ok=True, phase="ready", command=token, id=ready["id"], pid=ready["pid"]),
                f"Wrong window confirmation: {ready}")
        if not lose_reply:
            require(prior == (ready["id"], ready["pid"]), "Recovered a different window")
        for field in ("command", "pid", "id"):
            self.expect(self.panel).to_have_attribute("data-" + ("instance-id" if field == "id" else field),
                                                      ready[field])
        self.expect(self.panel.locator("#openNote")).to_contain_text("PID " + ready["pid"])
        self._capture("ready")
        return self.submission, ready

    def choose(self, ready):
        key, pid = ready["id"], ready["pid"]
        choose = self.panel.locator("#openChoose")
        if self.inspections:
            # A second launch cannot redirect an unsent edit to a new window.
            self.page.locator("#designerValue").fill("0,375")
            self.expect(choose).to_be_disabled()
            self.expect(self.page.locator("#designerPanel")).not_to_have_attribute("data-instance-id", key)
            self.page.locator("#designerReset").click()
        self.inspections.add(key)
        with self.page.expect_response(lambda r: self._status(r.request, ready["command"])) as fresh, \
                self.page.expect_response(lambda r: r.request.method == "POST" and
                                          r.url == self.base + "api/designer" and
                                          r.request.post_data_json == dict(action="inspect", id=key)) as inspected:
            choose.click()
        require(fresh.value.status == 200 and fresh.value.json() == ready, "Changed address during selection")
        state = inspected.value.json()
        require(inspected.value.status == 200 and state["ok"] is True and state["id"] == key
                and state["pid"] == pid, f"Inspected the wrong process: {state}")
        self.inspections = {key}
        panel = self.page.locator("#designerPanel")
        self.expect(panel).to_have_attribute("data-instance-id", key)
        self.expect(panel).to_have_attribute("data-pid", pid)
        self.expect(panel).to_have_attribute("data-revision", state["revision"])
        self.expect(panel).to_have_attribute("data-channel", state["channels"][0]["channel"])
        self.expect(panel.locator("#designerCurrent")).to_have_attribute("data-value", "1")
        self.expect(panel.locator("#designerValue")).to_have_value("")
        self._capture("selected")
        return state
