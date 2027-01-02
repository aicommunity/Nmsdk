"""Edit two disposable Fig5 designers through the real local portal."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import json
import math
from pathlib import Path
import tempfile
import threading
import urllib.error
import urllib.request
import uuid

from desktop_integration import environment, fig5, instances_reply, launch
from dispatch_integration import Session, command, require, sha, stop, until


def valid_uuid(value):
    try:
        parsed = uuid.UUID(value)
        return bool(parsed.int) and str(parsed) == value
    except (ValueError, TypeError, AttributeError):
        return False


def edit(state, value):
    return command("edit", id=state["id"], project=state["project"], revision=state["revision"],
                   channel=state["channels"][0]["channel"], component="PGenerator",
                   property="Amplitude", value=value)


def verify_state(state, amplitude, dirty, previous=None):
    require(set(state) == {"ok", "version", "id", "pid", "project", "revision", "label",
                           "dirty", "channels"} and state["ok"] is True
            and type(state["version"]) is int and state["version"] == 1
            and state["label"] == "Fig5" and state["dirty"] is dirty
            and valid_uuid(state["project"]) and valid_uuid(state["revision"]),
            "Incorrect or unexpected designer fields")
    channels = state["channels"]
    require(isinstance(channels, list) and len(channels) == 1, "Wrong Fig5 channel count")
    row = channels[0]
    require(set(row) == {"index", "channel", "amplitude"} and valid_uuid(row["channel"])
            and type(row["index"]) is int and row["index"] == 0
            and type(row["amplitude"]) in (int, float) and math.isfinite(row["amplitude"])
            and row["amplitude"] == amplitude, f"Unexpected channel or amplitude, expected {amplitude}")
    if previous:
        require(state["revision"] != previous["revision"]
                and state == dict(previous, revision=state["revision"], dirty=dirty,
                                  channels=[dict(previous["channels"][0], amplitude=amplitude)]),
                "Edit did not advance only the addressed revision and value")


class Designer:
    def __init__(self, session, known):
        self.session = session
        self.known = known

    def online(self):
        def ready():
            require(all(proc.poll() is None for proc, _ in self.known.values()), "Designer exited")
            states = instances_reply(self.session, self.known)
            return all(states.get(key) == "online" for key in self.known)
        until(ready, 20)
        require(self.session.api()["runs"] == [], "Unexpected calculation")

    def post(self, message, *, reject=None, omit=None):
        headers = {"X-NeuroModeler": "portal", "Origin": self.session.url.rstrip("/"),
                   "Content-Type": "application/json"}
        if omit:
            del headers[omit]
        request = urllib.request.Request(self.session.url + "api/designer",
                                         json.dumps(message, allow_nan=False).encode(), headers)
        try:
            response = self.session.http.open(request, timeout=8)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            if reject:
                require(response.code == reject, f"Expected refusal {reject}, got {response.code}")
                return
            if response.code not in (200, 409) or response.headers.get_content_type() != "application/json":
                # Preserve the transport diagnostic without logging project data or credentials.
                error = "unclassified"
                try:
                    details = json.loads(response.read(512))
                    if isinstance(details, dict) and details.get("error") in (
                            "instance_unavailable", "dispatcher_unavailable", "outcome_unknown"):
                        error = details["error"]
                except (ValueError, UnicodeError):
                    pass
                raise ValueError(f"{message['action']} returned HTTP {response.code} ({error})")
            data = json.load(response)
            key = message["id"]
            require(data["ok"] is (response.code == 200) and data["id"] == key
                    and data["pid"] == str(self.known[key][0].pid)
                    and type(data["version"]) is int and data["version"] == 1,
                    "Reply did not identify the addressed designer")
            if not data["ok"]:
                require(set(data) == {"ok", "error", "version", "id", "pid"},
                        "Unexpected conflict fields")
            return data

    def inspect(self, key):
        data = self.post({"action": "inspect", "id": key})
        require(data["ok"], f"Inspection failed: {data.get('error')}")
        return data

    def conflict(self, message, code):
        result = self.post(message)
        require(not result["ok"] and result["error"] == code,
                f"Expected {code}, got {result.get('error', 'success')}")

    def accepted(self, previous, message, result):
        require(result["ok"] and result["command"] == message["command"]
                and result["replayed"] is False and type(result["applied"]) in (int, float)
                and result["applied"] == message["value"], f"Edit failed: {result.get('error')}")
        state = self.inspect(previous["id"])
        verify_state(state, message["value"], True, previous)
        require(result == dict(state, command=message["command"], replayed=False,
                               applied=message["value"]), "Edit receipt differs from live state")
        return state


def exercise(api, first, second):
    original, other = api.inspect(first), api.inspect(second)
    for state in (original, other):
        verify_state(state, 1, False)
    require(original["project"] != other["project"]
            and original["channels"][0]["channel"] != other["channels"][0]["channel"],
            "Two copies of Fig5 share a project or channel identity")
    request = edit(original, 0.5)
    for field in ("Origin", "X-NeuroModeler"):
        api.post(request, omit=field, reject=403)
    for invalid in (dict(request, extra=True), dict(request, value="0.5"), dict(request, value=True),
                    dict(request, command=str(uuid.UUID(int=0))), dict(request, property="Delay")):
        api.post(invalid, reject=400)
    api.conflict(dict(edit(original, 0.25), project=other["project"]), "project_changed")
    api.conflict(dict(edit(original, 0.25), channel=other["channels"][0]["channel"]), "channel_changed")
    require(api.inspect(first) == original and api.inspect(second) == other, "Refusal changed a project")

    receipt = api.post(request)
    current = api.accepted(original, request, receipt)
    require(api.post(request) == dict(receipt, replayed=True), "Duplicate edit was applied again")
    api.conflict(dict(request, value=0.25), "command_conflict")
    api.conflict(edit(original, 0.75), "revision_conflict")
    require(api.inspect(first) == current, "Replay or rejected edit changed the revision")

    # Both clients start from exactly the same revision. Either can win.
    barrier = threading.Barrier(2, timeout=8)

    def send(message):
        barrier.wait()
        return api.post(message)

    contenders = [edit(current, -0.25), edit(current, 1.25)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = list(pool.map(send, contenders))
    require(sum(reply["ok"] for reply in replies) == 1, "Expected exactly one accepted edit")
    winner = next(i for i, reply in enumerate(replies) if reply["ok"])
    require(replies[1 - winner]["error"] == "revision_conflict", "Lost edit was not a revision conflict")
    final = api.accepted(current, contenders[winner], replies[winner])
    require(api.inspect(second) == other, "Edit reached the second copy of Fig5")

    stop(api.session.manager)
    api.session.api(status=503)
    api.session.start_manager()
    api.online()
    require(api.inspect(first) == final and api.inspect(second) == other, "Restart lost desktop state")
    # A replay returns the original receipt, while the live model retains the later edit.
    require(api.post(request) == dict(receipt, replayed=True), "Restart lost the original receipt")
    require(api.inspect(first) == final, "Late replay replaced a newer edit")
    return final, other


def observe(browser, api, initial, other):
    from playwright.sync_api import expect

    page, url = browser.page, api.session.url
    edits, hidden_receipts = [], []

    def intercept(route):
        request = route.request
        if request.method == "GET" and request.url.startswith(url):
            route.continue_()
            return
        if request.method == "POST" and request.url == url + "api/designer":
            body = request.post_data_json
            if body.get("action") == "inspect":
                route.continue_()
                return
            if body.get("action") == "edit":
                edits.append(body)
                if len(edits) == 1:
                    route.continue_()
                    return
                if len(edits) == 2:
                    # The desktop has really applied the change. Only the
                    # acknowledgement on its way back to the browser is lost.
                    reply = route.fetch()
                    hidden_receipts.append(reply.json())
                    route.fulfill(status=503, content_type="application/json",
                                  body='{"ok":false,"error":"outcome_unknown"}')
                    return
        browser.failures.append(f"Unexpected {request.method} {request.url}")
        route.abort()

    def choose(key):
        return page.locator(f'#instances > li[data-instance-id="{key}"] button[data-action="inspect"]')

    panel = page.locator("#designerPanel")
    field, apply = panel.locator("#designerValue"), panel.locator("#designerApply")
    refresh = panel.locator("#designerRefresh")
    selected = panel.locator("#designerChannel")

    def displayed(state):
        channel = state["channels"][0]
        for key, value in (("instance-id", state["id"]), ("pid", state["pid"]),
                           ("project", state["project"]), ("revision", state["revision"]),
                           ("channel", channel["channel"]), ("dirty", str(state["dirty"]).lower())):
            expect(panel).to_have_attribute("data-" + key, value)
        expect(selected).to_have_value(channel["channel"])
        expect(selected.locator("option:checked")).to_have_text(f"Канал {channel['index']}")
        value = panel.locator("#designerCurrent").get_attribute("data-value")
        require(value and float(value) == channel["amplitude"], "Displayed amplitude differs from Fig5")

    def views(phase):
        for width in (1360, 390, 320):
            page.set_viewport_size({"width": width, "height": 850})
            for control in (field, apply, refresh, selected, panel.locator("#designerNote")):
                expect(control).to_be_visible()
                box = control.bounding_box()
                require(box and box["x"] >= -1 and box["x"] + box["width"] <= width + 1,
                        f"Designer control clipped at {width}")
            require(page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                    f"Horizontal overflow at {width}")
            if browser.out and width != 320:
                name = f"{browser.browser_name}-{phase}-{width}.png"
                page.screenshot(path=str(browser.out / name), full_page=True)
        page.set_viewport_size({"width": 1360, "height": 850})

    def verify_sent(index, previous, value):
        require(len(edits) == index + 1, "Missing or repeated browser edit")
        key = edits[index]["command"]
        require(valid_uuid(key) and edits[index] == dict(edit(previous, value), command=key),
                "Browser submitted the wrong edit address, revision or value")

    page.route("**/*", intercept)
    page.goto(url + "#control")
    key = initial["id"]
    choose(key).click()
    expect(panel).to_have_attribute("data-state", "ready", timeout=12000)
    displayed(initial)
    field.fill("1e999")
    expect(field).to_have_attribute("aria-invalid", "true")
    expect(apply).to_be_disabled()
    field.fill("0,375")
    expect(panel).to_have_attribute("data-state", "editing")
    expect(choose(other["id"])).to_be_disabled()
    expect(selected).to_be_disabled()
    expect(panel.locator("#designerClose")).to_be_disabled()

    concurrent = edit(initial, 0.625)
    latest = api.accepted(initial, concurrent, api.post(concurrent))
    expect(panel).to_have_attribute("data-state", "conflict", timeout=12000)
    expect(field).to_have_value("0,375")
    expect(apply).to_be_disabled()
    expect(panel.locator("#designerCurrent")).to_have_attribute("data-value", "0.625")
    views("conflict")
    refresh.click()
    expect(apply).to_be_enabled()
    expect(field).to_have_value("0,375")
    displayed(latest)
    require(not edits and api.inspect(key) == latest, "Refreshing submitted a draft")
    apply.click()
    expect(panel).to_have_attribute("data-state", "applied", timeout=12000)
    verify_sent(0, latest, 0.375)
    current = api.inspect(key)
    verify_state(current, 0.375, True, latest)
    displayed(current)
    views("applied")

    field.fill("0.875")
    apply.click()
    expect(panel).to_have_attribute("data-state", "unknown", timeout=12000)
    expect(apply).to_be_disabled()
    verify_sent(1, current, 0.875)
    require(edits[0]["command"] != edits[1]["command"], "Browser reused a command identifier")
    receipt, = hidden_receipts
    final = api.accepted(current, edits[1], receipt)
    refresh.click()
    expect(panel).to_have_attribute("data-state", "editing", timeout=12000)
    expect(field).to_have_value("0.875")
    expect(apply).to_be_disabled()
    displayed(final)
    require(len(edits) == 2 and api.inspect(key) == final, "Browser automatically retried an edit")
    require(api.inspect(other["id"]) == other, "Browser edit changed the other designer")
    require(not browser.failures, str(browser.failures))


def project_files(base, inputs):
    # RDK can produce diagnostic logs. The configuration, history, Watch and
    # settings must not be rewritten, even to the same bytes, by an edit.
    result = {}
    copies = sorted(base.glob("desktop-*/Fig5"))
    require(len(copies) == 2, "Expected two private Fig5 copies")
    for folder in copies:
        require(fig5(folder) == inputs, "A designer wrote to its input files")
        for path in folder.rglob("*"):
            key = path.relative_to(folder)
            # UModernDiagramCacheManager persists its redraw cache on a timer.
            # Exclude only the two known cache paths and the event log.
            if key.parts[0] == "EventsLog" or key.as_posix() in {
                    ".cache/component_cache.bin", ".cache/component_cache.json"}:
                continue
            require(not path.name.startswith(".rdk-save") and not path.name.endswith(".Output.txt"),
                    "Unexpected save or calculation in a designer")
            if path.is_file():
                result[path.relative_to(base)] = sha(path), path.stat().st_mtime_ns
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "dispatcher", "console", "gui", "project"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    project = args.project.resolve(strict=True)
    gui = args.gui.resolve(strict=True)
    files = fig5(project)
    checks = ["two private designers", "same labels and distinct addresses", "origin and marker",
              "strict command fields", "foreign project", "foreign channel", "edit readback",
              "duplicate receipt", "command conflict", "stale revision", "concurrent edits",
              "dispatcher restart", "late replay"]
    with tempfile.TemporaryDirectory(prefix="nm-edit-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances = base / "instances"
        instances.mkdir(mode=0o700)
        (base / "ipc").mkdir(mode=0o700)
        session = Session(base, args.portal.resolve(strict=True), args.dispatcher.resolve(strict=True),
                          args.console.resolve(strict=True), project)
        session.env = environment(base, instances)
        stack.callback(session.close)
        known = {}
        first = launch(stack, gui, instances, files, known)
        second = launch(stack, gui, instances, files, known)
        require(known[first][0].pid != known[second][0].pid, "Expected independent processes")
        session.start_manager()
        session.start_web()
        api = Designer(session, known)
        api.online()
        before = project_files(base, files)
        changed, untouched = exercise(api, first, second)
        require(before == project_files(base, files), "HTTP edits silently saved a project")
        report = {"instances": len(known), "gui_sha256": sha(gui), "checks": checks}
        if args.browser:
            from browser_instances import BrowserObserver
            browser = BrowserObserver(stack, args.browser, args.out)
            observe(browser, api, untouched, changed)
            checks += ["browser draft retained", "explicit refresh", "browser edit readback",
                       "lost acknowledgement", "no automatic retry", "responsive form"]
            report.update(browser=args.browser, widths=[1360, 390, 320])
        api.online()
        after = project_files(base, files)
        modified = [str(p) for p in set(before) | set(after) if before.get(p) != after.get(p)]
        require(not modified, f"Unexpected changes to designer files {modified}")
        require({p.name: sha(p) for p in session.project.iterdir()} == session.before,
                "The dispatcher's project changed")
    require(fig5(project) == files, "Original project changed")
    checks += ["no silent save", "unchanged originals", "empty queue"]
    report["status"] = "passed"
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
