"""Drive in-window Fig5 through the portal alongside application_run.py."""
from application_run import checked, control, start
from designer_integration import valid_uuid
from dispatch_integration import require
from native_browser import NativeBrowser


class ApplicationBrowser(NativeBrowser):
    def __init__(self, stack, args, session):
        self.target = self.drop = self.lost = None
        self.block_status = False
        super().__init__(stack, args, session)
        self.live = self.page.locator("#applicationRun")

    def _route(self, route):
        request = route.request
        if request.method == "POST" and request.url == self.session.url + "api/designer":
            body = request.post_data_json
            if self.target and body == self.target:
                if self.block_status:
                    return route.fulfill(status=503, json={"ok": False, "error": "instance_unavailable"})
                return route.continue_()
            if self.drop and self.allowed and self.drop == body.get("action"):
                token = body.get("command")
                if valid_uuid(token) and body == dict(self.allowed[1], command=token):
                    self.allowed = self.drop = None
                    # Lose only the acknowledgement. The real GUI must already
                    # have accepted the command. No second write is permitted.
                    response = route.fetch(max_redirects=0)
                    self.lost = body, response.status, response.json()
                    if body["action"] in ("applicationStart", "applicationStimulate"):
                        # The automatic status poll must not settle the command
                        # until we have observed its recovery after navigation.
                        self.block_status = True
                        return route.fulfill(status=503, json={"ok": False, "error": "outcome_unknown"})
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
        self._schedule(run)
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

    def _schedule(self, run):
        interactive = run.get("mode") == "interactive"
        self.expect(self.live).to_have_attribute("data-mode", "interactive" if interactive else "fixed")
        if not interactive:
            self.expect(self.live.locator("#applicationSchedule")).to_be_hidden()
            return
        stimuli = run["stimuli"]
        counts = dict(scheduled=len(stimuli), applied=run["applied"], unconfirmed=run["unconfirmed"])
        for field, value in counts.items():
            self.expect(self.live).to_have_attribute("data-" + field, str(value))
        form = self.live.locator("#applicationStimulusForm")
        if run["phase"] == "paused" and len(stimuli) < 128:
            self.expect(form).to_be_visible()
        else:
            self.expect(form).to_be_hidden()
        items = self.live.locator("#applicationChanges > li")
        self.expect(items).to_have_count(len(stimuli))
        applied = set(sorted(range(len(stimuli)), key=lambda i: stimuli[i]["tick"])[:run["applied"]])
        for i, item in enumerate(stimuli):
            state = "pending" if run["phase"] in ("running", "paused") else "skipped"
            if run["unconfirmed"] == i + 1:
                state = "unconfirmed"
            elif i in applied:
                state = "applied"
            node = items.nth(i)
            for name in ("command", "actor", "tick"):
                self.expect(node).to_have_attribute("data-" + name, str(item[name]))
            self.expect(node).to_have_attribute("data-number", str(i+1))
            self.expect(node).to_have_attribute("data-state", state)
            require(float(node.get_attribute("data-amplitude")) == item["amplitude"], "Changed scheduled amplitude")

    def _recover_write(self, body, run):
        token = body["command"]
        start_action = body["action"] == "applicationStart"
        if start_action:
            require(run["source"]["command"] == token and run["phase"] == "paused" and run["ticks"] == 0,
                    "The lost response did not confirm the requested reset")
        else:
            item = dict(command=token, actor="browser", tick=body["tick"], amplitude=body["amplitude"])
            require(run["stimuli"][-1] == item and run["control"] != body["control"],
                    "The lost response did not confirm the scheduled command")

        def pending():
            self.expect(self.live).to_have_attribute("data-state", "unknown")
            self.expect(self.live.locator("#applicationPending")).to_contain_text(token)
            self.expect(self.live.locator("#applicationStart")).to_be_disabled()
            self.expect(self.live.locator("#applicationRetry")).to_be_hidden()
            self.expect(self.live.locator("#applicationRelease")).to_be_hidden()
            self.check()

        def status(response):
            req = response.request
            return (req.method == "POST" and req.url == self.session.url + "api/designer"
                    and req.post_data_json == dict(action="application", id=body["id"], pid=body["pid"]))

        pending()
        self.page.reload()
        self.target = self.inspection = None
        with self.page.expect_response(status) as unavailable:
            self._select(body)
        require(unavailable.value.status == 503, "Unconfirmed start was reconciled before selection")
        pending()
        self._capture(("start" if start_action else "stimulus") + "-pending-after-reload")
        # NativeBrowser permits each write once. Only an addressed read can
        # now account for the original command, even in a freshly loaded tab.
        with self.page.expect_response(lambda r: status(r) and r.status == 200) as recovered:
            self.block_status = False
            self.live.locator("#applicationRefresh").click()
        require(checked(recovered.value.json(), body) == run, "Status did not identify the accepted command")
        self.expect(self.live).to_have_attribute("data-state", "ready")
        self.expect(self.live).to_have_attribute("data-run-id", run["runId"])
        if start_action:
            self.expect(self.live.locator("#applicationSource")).to_have_text(token)
        else:
            self._schedule(run)
        self.expect(self.live.locator("#applicationRecovery")).to_be_hidden()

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
        if lose_reply and action == "applicationResume":
            button.click()
            # The next action needs to pause an actual running model promptly.
            self.page.wait_for_function(
                """() => {const a=document.querySelector('#applicationRun').dataset;
                    return a.state==='ready' && a.phase==='running' && Number(a.ticks)>0}""")
        else:
            with self.page.expect_response(lambda r: r.request.method == "POST" and r.url == url
                                           and r.request.post_data_json["action"] == action) as result:
                button.click()
            response = result.value
            body, status, reply = response.request.post_data_json, response.status, response.json()
            if lose_reply:
                require(status == 503 and reply == dict(ok=False, error="outcome_unknown"),
                        "The browser received the command acknowledgement")
        if lose_reply:
            require(self.lost is not None, "Did not intercept the actual GUI response")
            body, status, reply = self.lost
            self.lost = None
        self.check()
        require(status == 200 and reply["ok"] is True and reply["replayed"] is False,
                f"Unexpected GUI response to {action}: {status} {reply}")
        if lose_reply:
            if action in ("applicationStart", "applicationStimulate"):
                self._recover_write(body, checked(reply, expected, body))
            self.expect(self.live).to_have_attribute("data-command", body["command"])
            self.expect(self.live.locator("#applicationNote")).to_contain_text("подтверждена при сверке")
            self.check()
        return body, reply

    def start(self, state, lose_reply=False, interactive=False):
        self._select(state)
        self.live.locator("#applicationInteractive").set_checked(interactive)
        return self._command(start(state, interactive=True) if interactive else start(state), lose_reply)

    def stimulate(self, run, tick, amplitude, lose_reply=False):
        self.expect(self.live).to_have_attribute("data-control", run["control"])
        field = self.live.locator("#applicationTick")
        level = self.live.locator("#applicationAmplitude")
        button = self.live.locator("#applicationStimulate")
        field.fill("3200")
        level.fill("0,25")
        self.expect(button).to_be_disabled()
        field.fill(str(tick))
        level.fill("1,2")
        self.expect(button).to_be_disabled()
        level.fill(str(amplitude).replace(".", ","))
        self.expect(button).to_be_enabled()
        expected = dict(control(run, "applicationStimulate"), tick=tick, amplitude=amplitude)
        return self._command(expected, lose_reply)

    def resume(self, run, lose_reply=False):
        return self._command(control(run, "applicationResume"), lose_reply)

    def pause(self, run):
        return self._command(control(run, "applicationPause"))

    def cancel(self, run):
        return self._command(control(run, "applicationCancel"))

    def result(self, run):
        require(run["phase"] == "completed", "Expected a completed in-window run")
        self.observe(run)
