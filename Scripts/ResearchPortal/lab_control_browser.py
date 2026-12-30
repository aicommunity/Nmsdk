"""Use the portal controls alongside lab_control.py's real laboratory and Qt driver."""
from browser_instances import BrowserObserver
from designer_integration import valid_uuid
from dispatch_integration import require
from lab_control import address, receipt, validate


class LabControlBrowser:
    def __init__(self, stack, args, session):
        from playwright.sync_api import expect

        self.observer = BrowserObserver(stack, args.browser, args.out)
        self.page, self.expect = self.observer.page, expect
        self.base = session.url
        self.panel = self.page.locator("#labControl")
        self.allowed_status, self.commands = [], set()
        self.expected = self.submission = self.lookup = None
        self.bad_status = self.bad_receipt = self.lose_reply = False
        self.spent = self.genuine = None
        self.page.route("**/*", self._route)
        self.page.goto(self.base + "#control")

    def _route(self, route):
        req = route.request
        if req.method == "GET" and req.url.startswith(self.base):
            return route.continue_()
        if req.method == "POST" and req.url == self.base + "api/lab":
            body = req.post_data_json
            if body in self.allowed_status:
                if self.spent:
                    response = route.fetch(max_redirects=0)
                    status = response.json()
                    if status.get("phase") != "paused":
                        return route.fulfill(response=response)
                    # Preserve the live count, actor, command and process.
                    # Only the control token predates the confirmed step.
                    self.genuine = status
                    return route.fulfill(status=200, json=dict(status, control=self.spent))
                if self.bad_status:
                    response = route.fetch(max_redirects=0)
                    return route.fulfill(status=200, json=dict(response.json(), runId=body["project"]))
                return route.continue_()
            token = body.get("command")
            if self.expected and body == dict(self.expected, command=token) and valid_uuid(token) \
                    and token not in self.commands:
                self.commands.add(token)
                self.expected = None
                response = route.fetch(max_redirects=0)
                self.submission = body, response.json()
                if response.status != 200:
                    self.observer.failures.append(f"Mutation rejected: {self.submission}")
                if self.lose_reply:
                    return route.fulfill(status=503, json={"ok": False, "error": "outcome_unknown"})
                return route.fulfill(response=response)
            if body == self.lookup:
                self.lookup = None
                response = route.fetch(max_redirects=0)
                if response.status != 200 or response.json() != dict(self.submission[1], replayed=True):
                    self.observer.failures.append("Wrong receipt from the original laboratory")
                if self.bad_receipt:
                    return route.fulfill(status=200, json=dict(response.json(), replayed=False))
                self.spent = body["control"]
                return route.fulfill(response=response)
        self.observer.failures.append(f"Unexpected {req.method} {req.url} {req.post_data}")
        return route.abort()

    def check(self):
        require(not self.observer.failures, str(self.observer.failures))
        require(self.expected is None and self.lookup is None, "A requested command or read did not arrive")

    def select(self, row):
        lab, run = row["lab"], row["lab"]["run"]
        target = dict(id=row["id"], pid=row["pid"], project=lab["project"], runId=run["id"])
        self.allowed_status.append(dict(action="labStatus", **target))
        parent = self.page.locator(f'#instances > li[data-instance-id="{row["id"]}"][data-pid="{row["pid"]}"]')
        self.expect(parent.locator(".instanceLab")).to_have_attribute("data-run-id", run["id"], timeout=12000)
        button = parent.locator('[data-action="lab"]')
        self.expect(button).to_be_enabled(timeout=12000)
        button.click()
        self.expect(self.panel).to_be_visible()
        self.expect(self.panel.locator("#labTarget")).to_contain_text(lab["label"])
        self.expect(self.panel.locator("#labTarget")).to_contain_text("PID " + row["pid"])
        self.expect(self.panel.locator("#labProjectId")).to_have_text(lab["project"])
        self.expect(self.panel.locator("#labRunId")).to_have_text(run["id"])

    def observe(self, status):
        attrs = {"instance-id": status["id"], "pid": status["pid"], "project": status["project"],
                 "run-id": status["runId"], "child-pid": status["childPid"], "control": status["control"],
                 "phase": status["phase"], "ticks": str(status["ticks"]), "actor": status["actor"],
                 "command": status["command"], "pending": ""}
        for field, value in attrs.items():
            self.expect(self.panel).to_have_attribute("data-" + field, value, timeout=12000)
        self.expect(self.panel.locator("#labCurrent")).to_contain_text("тактов " + str(status["ticks"]))
        if status["childPid"]:
            self.expect(self.panel.locator("#labAddress")).to_contain_text("PID " + status["childPid"])
            self.expect(self.panel.locator("#labStep")).to_be_enabled(timeout=12000)
        else:
            self.expect(self.panel.locator("#labAddress")).not_to_contain_text("PID")
            self.expect(self.panel.locator("#labActions button:visible")).to_have_count(1)
        self.observer.visits += 1
        for width in (320, 390, 1360):
            self.page.set_viewport_size({"width": width, "height": 850})
            require(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                    f"Laboratory controls overflow at {width}")
            if self.observer.out and width != 320:
                name = f"control-{self.observer.visits:02}-{width}.png"
                self.panel.screenshot(path=str(self.observer.out / name))
        self.check()

    def _recover(self, body):
        self.expect(self.panel).to_have_attribute("data-state", "unknown")
        self.page.reload()
        self.expect(self.panel).to_have_attribute("data-pending", body["command"])
        for corrupt in (True, False):
            self.bad_receipt = corrupt
            self.lookup = receipt(body)
            self.panel.locator("#labReceipt").click()
            if corrupt:
                self.expect(self.panel.locator("#labRelease")).to_be_visible()
                self.expect(self.panel).to_have_attribute("data-state", "unknown")
                self.expect(self.panel).to_have_attribute("data-receipt", "")
            else:
                self.expect(self.panel).to_have_attribute("data-receipt", body["command"])
            self.check()
        self.expect(self.panel.locator("#labIssue")).to_have_text("Ответ лаборатории не подтверждён.", timeout=12000)
        validate(dict(action="labStatus", **address(body)), self.genuine)
        require(self.genuine["control"] != body["control"] and self.genuine["command"] == body["command"]
                and self.genuine["ticks"] == self.submission[1]["ticks"] + 1,
                "The control check must use the acknowledged single step")
        self.expect(self.panel).to_have_attribute("data-state", "unavailable")
        for action in ("labStep", "labResume", "labPause", "labCancel"):
            self.expect(self.panel.locator("#" + action)).to_be_disabled()
        self.spent = None
        self.panel.locator("#labRefresh").click()
        self.expect(self.panel).to_have_attribute("data-state", "ready", timeout=12000)
        self.expect(self.panel).to_have_attribute("data-control", self.genuine["control"])
        self.expect(self.panel).to_have_attribute("data-ticks", str(self.genuine["ticks"]))
        self.expect(self.panel.locator("#labStep")).to_be_enabled()
        self.check()

    def _send(self, status, action, lose_reply=False):
        self.expect(self.panel).to_have_attribute("data-control", status["control"], timeout=12000)
        self.expected = dict(action=action, **address(status), control=status["control"])
        self.submission, self.lose_reply = None, lose_reply
        button = "#labCommit" if action == "labCancel" else "#" + action
        with self.page.expect_response(lambda r: r.request.method == "POST" and
                                       r.url == self.base + "api/lab" and
                                       r.request.post_data_json.get("action") == action):
            self.panel.locator(button).click()
        self.check()
        body, reply = self.submission
        validate(body, reply)
        if lose_reply:
            self._recover(body)
        self.expect(self.panel).to_have_attribute("data-receipt", body["command"])
        self.expect(self.panel.locator("#labProof")).to_contain_text(body["command"])
        self.check()
        return body, reply

    def step(self, status, lose_reply=False):
        return self._send(status, "labStep", lose_reply)

    def pause(self, status):
        return self._send(status, "labPause")

    def resume(self, status):
        return self._send(status, "labResume")

    def cancel(self, status, decline=False):
        self.panel.locator("#labCancel").click()
        prompt = self.panel.locator("#labConfirmation")
        self.expect(prompt).to_be_visible()
        self.expect(prompt).to_contain_text(status["runId"])
        self.expect(prompt).to_contain_text("PID " + status["childPid"])
        if not decline:
            return self._send(status, "labCancel")
        self.page.keyboard.press("Escape")
        self.expect(prompt).to_be_hidden()
        # A wrong status returned while the operator is deciding must
        # dismiss the confirmation and cannot authorize a stop.
        self.panel.locator("#labCancel").click()
        self.expect(prompt).to_be_visible()
        self.bad_status = True
        self.expect(prompt).to_be_hidden(timeout=12000)
        self.expect(self.panel.locator("#labCancel")).to_be_disabled()
        self.bad_status = False
        self.panel.locator("#labRefresh").click()
        self.expect(self.panel.locator("#labCancel")).to_be_enabled()
        self.check()
