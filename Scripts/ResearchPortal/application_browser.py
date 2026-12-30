"""Drive in-window Fig5 through the portal alongside application_run.py."""
from application_run import control, start
from designer_integration import valid_uuid
from dispatch_integration import require
from native_browser import NativeBrowser


class ApplicationBrowser(NativeBrowser):
    def __init__(self, stack, args, session):
        self.target = self.drop = self.lost = None
        super().__init__(stack, args, session)
        self.live = self.page.locator("#applicationRun")

    def _route(self, route):
        request = route.request
        if request.method == "POST" and request.url == self.session.url + "api/designer":
            body = request.post_data_json
            if self.target and body == self.target:
                return route.continue_()
            if self.drop and self.allowed and self.drop == body.get("action"):
                token = body.get("command")
                if valid_uuid(token) and body == dict(self.allowed[1], command=token):
                    self.allowed = self.drop = None
                    # Lose only the acknowledgement. The real GUI must already
                    # have accepted the command. No second write is permitted.
                    response = route.fetch(max_redirects=0)
                    self.lost = body, response.status, response.json()
                    return route.abort()
        return super()._route(route)

    def _select(self, source):
        key, pid = source["id"], source["pid"]
        if self.target:
            require(self.target == dict(action="application", id=key, pid=pid), "Unexpected process switch")
            return
        self.inspection = dict(action="inspect", id=key)
        row = self.page.locator(f'#instances > li[data-instance-id="{key}"][data-pid="{pid}"]')
        row.locator('[data-action="inspect"]').click()
        self.expect(self.page.locator("#designerBackground")).to_be_checked()
        self.expect(self.live).to_be_hidden()
        self.target = dict(action="application", id=key, pid=pid)
        self.page.locator("#designerApplication").check()
        self.expect(self.live).to_be_visible()

    def edit(self, state, value):
        if self.target:
            self.expect(self.page.locator("#designerPanel")).to_have_attribute("data-revision", state["revision"])
            self.page.locator("#designerClose").click()
            self.target = None
        return super().edit(state, value)

    def observe(self, run):
        source = run["source"]
        self._select(source)
        self.expect(self.live).to_have_attribute("data-control", run["control"])
        self.expect(self.live).to_have_attribute("data-state", "ready")
        fields = {"instance-id": source["id"], "pid": source["pid"], "run-id": run["runId"],
                  "phase": run["phase"], "initiated-by": run["initiatedBy"], "actor": run["actor"],
                  "project": source["project"], "channel": source["channel"], "revision": source["revision"],
                  "command": run["command"], "ticks": str(run["ticks"]), "artifact": run["artifactSha256"],
                  "amplitude": f"{source['amplitude']:g}"}
        for field, value in fields.items():
            self.expect(self.live).to_have_attribute("data-" + field, value)
        self.expect(self.live.locator("#applicationAddress")).to_contain_text("PID " + source["pid"])
        self.expect(self.live.locator("#applicationOrigin")).to_contain_text(
            "из окна" if run["initiatedBy"] == "window" else "из браузера")
        self.expect(self.live.locator("#applicationProgress")).to_have_js_property("value", run["ticks"])
        if run["phase"] == "paused":
            for action in ("designerApply", "designerSave", "designerCopy"):
                self.expect(self.page.locator("#" + action)).to_be_disabled()
            self.expect(self.live.locator("#applicationResume")).to_be_enabled()
        proof = self.live.locator("#applicationProof")
        if not proof.evaluate("element => element.open"):
            self.live.locator("#applicationSummary").click()
        self.expect(self.live.locator("#applicationModel")).to_have_text(source["modelSha256"])
        self.expect(self.live.locator("#applicationSource")).to_have_text(source["command"])
        if run["artifactSha256"]:
            self.expect(self.live.locator("#applicationHash")).to_be_visible()
            self.expect(self.live.locator("#applicationHash")).to_have_text(run["artifactSha256"])
        else:
            self.expect(self.live.locator("#applicationHash")).to_be_hidden()
        self._capture(run["phase"])
        for width in (320, 390, 1360):
            self.page.set_viewport_size({"width": width, "height": 850})
            require(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                    f"Application panel overflow at {width}")
            if width == 390 and self.observer.out:
                self._capture("mobile-" + run["phase"])
        self.check()

    def _command(self, expected, lose_reply=False):
        action = expected["action"]
        button = self.live.locator("#" + action)
        if action in ("applicationStart", "applicationCancel"):
            button.click()
            self.expect(self.live).to_have_attribute("data-state", "confirm")
            self.expect(self.live.locator("#applicationScope")).to_contain_text(expected["revision"])
            self.expect(self.live.locator("#applicationWarning")).to_be_visible()
            self.live.locator("#applicationBack").click()
            self.expect(self.live).to_have_attribute("data-state", "ready")
            button.click()
            self._capture("confirm-" + action)
            button = self.live.locator("#applicationCommit")
        url = self.session.url + "api/designer"
        self.allowed = (url, expected)
        if lose_reply:
            self.drop = action
            button.click()
            # Inspect the settled command, without waiting for a screenshot.
            # The next action needs to pause an actual running model promptly.
            self.page.wait_for_function(
                """() => {const a=document.querySelector('#applicationRun').dataset;
                    return a.state==='ready' && a.phase==='running' && Number(a.ticks)>0}""")
            require(self.lost is not None, "Did not intercept the actual GUI response")
            body, status, reply = self.lost
            self.lost = None
            self.expect(self.live).to_have_attribute("data-command", body["command"])
            self.expect(self.live.locator("#applicationNote")).to_contain_text("подтверждена при сверке")
        else:
            with self.page.expect_response(lambda r: r.request.method == "POST" and r.url == url
                                           and r.request.post_data_json["action"] == action) as result:
                button.click()
            response = result.value
            body, status, reply = response.request.post_data_json, response.status, response.json()
        self.check()
        require(status == 200 and reply["ok"] is True and reply["replayed"] is False,
                f"Unexpected GUI response to {action}: {status} {reply}")
        return body, reply

    def start(self, state):
        self._select(state)
        return self._command(start(state))

    def resume(self, run, lose_reply=False):
        return self._command(control(run, "applicationResume"), lose_reply)

    def pause(self, run):
        return self._command(control(run, "applicationPause"))

    def cancel(self, run):
        return self._command(control(run, "applicationCancel"))

    def result(self, run):
        require(run["phase"] == "completed", "Expected a completed in-window run")
        self.observe(run)
