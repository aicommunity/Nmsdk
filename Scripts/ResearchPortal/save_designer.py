"""Verify save, independent copy and lost acknowledgements on a private live Qt designer."""
import argparse
from contextlib import contextmanager, ExitStack
import hashlib
import http.client
import json
from pathlib import Path
import tempfile
from urllib.parse import urlsplit
from xml.etree import ElementTree

from designer_integration import Designer, edit, valid_uuid, verify_state
from desktop_integration import environment, fig5, launch
from dispatch_integration import Session, command, require, sha, stop, until


FILES = (("project", "project.ini"), ("history", "History.xml"), ("interface", "Interface.xml"),
         ("settings", "settings.qt"), ("description", "README.md"), ("model/0", "Model_00.xml"),
         ("parameters/0", "Parameters_00.xml"))
ATTACHMENT = b"\x00\xffFig5\r\n"


def snapshot(*roots):
    result = {}
    for root in roots:
        for path in root.rglob("*"):
            part = path.relative_to(root)
            if part.parts[0] == "EventsLog" or part.as_posix() in {
                    ".cache/component_cache.bin", ".cache/component_cache.json"}:
                continue
            require(not path.is_symlink() and not path.name.startswith(".rdk-save"),
                    f"Unexpected project entry {part}")
            if path.is_file():
                info = path.stat()
                result[path] = sha(path), info.st_mtime_ns, info.st_ino
    return result


def documents(folder, amplitude, points):
    digest = hashlib.sha256()
    for role, name in FILES:
        path = folder / name
        require(path.is_file() and not path.is_symlink(), f"Missing project document {name}")
        digest.update(f"{role}:{sha(path)}\n".encode("ascii"))
    for name in ("Model_00.xml", "Parameters_00.xml"):
        cells = ElementTree.parse(folder / name).findall("./Model/Components/PGenerator/Parameters/Amplitude")
        require(len(cells) == 1 and float(cells[0].text) == amplitude, f"Wrong Fig5 stimulus in {name}")
    history = ElementTree.parse(folder / "History.xml").getroot()
    require(history.tag == "History" and int(history.attrib["Size"]) == points
            and [child.tag for child in history] == [f"save_point_{i+1}" for i in range(points)],
            "Missing or duplicate save point")
    require((folder / "attachment.bin").read_bytes() == ATTACHMENT, "Attachment lost or rewritten")
    return digest.hexdigest()


def operation(state, action):
    return command(action, **{k: state[k] for k in ("id", "pid", "project", "revision")})


def lookup(message):
    return dict(message, action="receipt", operation=message["action"])


def proof(state, message, reply, folder, replayed=False):
    operation = message["action"]
    original = operation == "save"
    expected = lookup(message)
    del expected["action"]
    digest = documents(folder, state["channels"][0]["amplitude"], 1 if original else 2)
    expected.update(ok=True, version=1, files=len(FILES), sha256=digest, replayed=replayed,
                    destination="original" if original else "NM-" + message["command"],
                    channels=state["channels"])
    require(reply == expected and type(reply["files"]) is int and reply["replayed"] is replayed
            and reply["ok"] is True and type(reply["version"]) is int
            and type(reply["channels"][0]["index"]) is int, f"Unexpected {operation} receipt {reply}")


def update(api, state, amplitude):
    message = edit(state, amplitude)
    return api.accepted(state, message, api.post(message))


def after_write(api, previous, dirty):
    state = api.inspect(previous["id"])
    verify_state(state, previous["channels"][0]["amplitude"], dirty, previous)
    return state


def lose_reply(api, message):
    # Send the real request and wait for an independent observation of the commit.
    # Close without reading the server's acknowledgement. Never resubmit here.
    address = urlsplit(api.session.url)
    connection = http.client.HTTPConnection(address.hostname, address.port, timeout=10)
    try:
        connection.request("POST", "/api/designer", json.dumps(message).encode(),
                           {"Origin": api.session.url.rstrip("/"), "X-NeuroModeler": "portal",
                            "Content-Type": "application/json"})
        until(lambda: api.inspect(message["id"])["revision"] != message["revision"], 15)
    finally:
        connection.close()


@contextmanager
def desktop(args, base, files):
    with ExitStack() as stack:
        instances, copies = base / "instances", base / "copies"
        for folder in (instances, copies, base / "ipc"):
            folder.mkdir(mode=0o700, parents=True)
        session = Session(base, args.portal, args.dispatcher, args.console, args.project)
        session.env = environment(base, instances)
        session.env["NMSDK_PORTAL_COPIES"] = str(copies)
        stack.callback(session.close)
        known = {}
        key = launch(stack, args.gui, instances, files, known, copies=copies)
        session.start_manager()
        session.start_web()
        api = Designer(session, known)
        api.online()
        yield api, key
        api.online()
        require({p.name: sha(p) for p in session.project.iterdir()} == session.before,
                "The dispatcher's project changed")


class Storage:
    """Permit one explicit write at a time. Every response comes from the live GUI."""

    def __init__(self, stack, args, api, key):
        from playwright.sync_api import expect
        from browser_instances import BrowserObserver
        self.expect = expect
        self.api = api
        self.url = api.session.url
        self.browser = BrowserObserver(stack, args.browser, args.out)
        self.page = self.browser.page
        self.panel = self.page.locator("#designerPanel")
        self.storage = self.panel.locator("#designerStorage")
        self.inspect = {"action": "inspect", "id": key}
        self.allowed = self.dropped = None
        self.requests = []
        self.reloading = False
        self.page.route("**/*", self.route)
        self.page.on("requestfailed", self.failed)
        self.page.goto(self.url + "#control")
        self.select()

    def select(self):
        key = self.inspect["id"]
        self.page.locator(f'#instances > li[data-instance-id="{key}"] button[data-action="inspect"]').click()
        self.expect(self.panel).to_have_attribute("data-state", "ready", timeout=12000)
        self.expect(self.panel).to_have_attribute("data-instance-id", key)

    def failed(self, request):
        if self.reloading and request.failure in ("net::ERR_ABORTED", "NS_BINDING_ABORTED"):
            # Navigation may cancel an in-flight poll. Never exempt writes or receipt lookups.
            if request.method == "GET" and request.url in (self.url + "api/instances", self.url + "api/runs"):
                return
            if (request.method == "POST" and request.url == self.url + "api/designer"
                    and request.post_data_json == self.inspect):
                return
        if request.url == self.url + "api/designer" and request.method == "POST":
            if self.dropped and request.post_data_json == self.dropped:
                return
        self.browser.failures.append(f"{request.failure} {request.url}")

    def route(self, route):
        request = route.request
        if request.method == "GET" and request.url.startswith(self.url):
            return route.continue_()
        if request.method == "POST" and request.url == self.url + "api/designer":
            data = request.post_data_json
            if data == self.inspect:
                return route.continue_()
            self.requests.append(data)
            if self.allowed and self.allowed == data:
                self.allowed = None
                response = route.fetch()
                self.result = data, response.json()
                if self.mode == "unknown":
                    # The real GUI has already responded. Only its HTTP acknowledgement is lost.
                    require(data["action"] == "save" and response.status == 200 and self.result[1]["ok"] is True,
                            "Expected a successful GUI save before replacing the response")
                    return route.fulfill(status=503, content_type="application/json",
                                         json={"ok": False, "error": "outcome_unknown"})
                if self.mode == "drop":
                    self.dropped = data
                    return route.abort()
                if self.mode == "corrupt":
                    # Preserve the command and digest but substitute another amplitude.
                    body = self.result[1]
                    row, = body["channels"]
                    return route.fulfill(status=response.status, content_type="application/json",
                                         json=dict(body, channels=[dict(row, amplitude=0.25)]))
                return route.fulfill(response=response)
        self.browser.failures.append(f"Unexpected {request.method} {request.url} {request.post_data}")
        return route.abort()

    def displayed(self, state):
        for field in ("project", "revision", "pid"):
            self.expect(self.panel).to_have_attribute("data-" + field, state[field], timeout=12000)
        self.expect(self.panel.locator("#designerCurrent")).to_have_attribute(
            "data-value", str(state["channels"][0]["amplitude"]))

    def check(self, phase):
        require(not self.browser.failures, str(self.browser.failures))
        if self.browser.out:
            self.page.screenshot(path=str(self.browser.out / f"{phase}.png"), full_page=True)

    def cancel_and_invalidate(self, state):
        self.displayed(state)
        self.panel.locator("#designerValue").fill("0,25")
        for action in ("Save", "Copy"):
            self.expect(self.storage.locator("#designer" + action)).to_be_disabled()
        self.panel.locator("#designerReset").click()
        self.storage.locator("#designerCopy").click()
        self.expect(self.storage).to_have_attribute("data-state", "confirm")
        self.storage.locator("#designerCancel").click()
        self.expect(self.storage.locator("#designerConfirmation")).to_be_hidden()
        self.storage.locator("#designerSave").click()
        self.expect(self.storage).to_have_attribute("data-state", "confirm")
        changed = update(self.api, state, 0.625)
        self.displayed(changed)
        self.expect(self.storage.locator("#designerConfirmation")).to_be_hidden()
        self.check("01-cancelled")
        return update(self.api, changed, 0.5)

    def send(self, message, mode):
        self.mode, self.allowed, self.result = mode, message, None
        button = "#designerReceipt" if message["action"] == "receipt" else "#designerCommit"
        self.storage.locator(button).click()
        if mode == "corrupt":
            # The state is unknown both before and after this particular lookup.
            self.page.wait_for_function("() => !document.querySelector('#designerReceipt').disabled")
        outcome = {"pass": "confirmed", "conflict": "rejected"}.get(mode, "unknown")
        self.expect(self.storage).to_have_attribute("data-state", outcome, timeout=12000)
        require(self.allowed is None and self.result, f"Missing browser request {message['action']}")
        if mode == "pass":
            data, receipt = self.result
            proof = self.storage.locator("#designerProof[open]")
            self.expect(proof).to_be_visible()
            for name in ("sha256", "destination", "files", "replayed"):
                value = receipt[name]
                self.expect(proof).to_have_attribute("data-" + name, str(value).lower() if type(value) is bool
                                                     else str(value))
            self.expect(proof.locator("#designerHash")).to_have_text(receipt["sha256"])
            self.expect(proof.locator("#designerProofCommand")).to_have_text(data["command"])
            self.expect(proof.locator("#designerProofRevision")).to_have_text(data["revision"])
            amplitude = str(receipt["channels"][0]["amplitude"]).replace(".", ",")
            self.expect(proof.locator("#designerProofChannels li")).to_have_text(f"Канал 0 · {amplitude}")
        elif mode == "conflict":
            self.expect(self.storage.locator("#designerStorageNote")).to_contain_text("на диске")
            self.expect(self.storage.locator("#designerProof")).to_be_hidden()
        else:
            self.expect(self.storage.locator("#designerReceipt")).to_be_visible()
            self.expect(self.storage.locator("#designerProof")).to_be_hidden()
        return self.result

    def submit(self, state, action, mode="pass"):
        self.displayed(state)
        self.storage.locator("#designer" + action.title()).click()
        self.expect(self.storage).to_have_attribute("data-state", "confirm")
        self.expect(self.storage).to_have_attribute("data-operation", action)
        self.expect(self.storage).to_have_attribute("data-revision", state["revision"])
        token = self.storage.get_attribute("data-command")
        require(valid_uuid(token), "Confirmation lacks a command identifier")
        result = self.send(dict(operation(state, action), command=token), mode)
        self.check({"pass": "02-saved", "drop": "03-lost", "conflict": "05-conflict",
                    "unknown": "01-save-unknown"}[mode])
        return result

    def recover(self, message, receipt, latest):
        self.displayed(latest)
        self.panel.locator("#designerRefresh").click()
        self.displayed(latest)
        self.expect(self.storage).to_have_attribute("data-state", "unknown")
        for mode in ("corrupt", "pass"):
            data, actual = self.send(lookup(message), mode)
            require(data == lookup(message) and actual == dict(receipt, replayed=True),
                    "Wrong receipt returned to the browser")
        self.displayed(latest)
        self.check("04-recovered")

    def reload_save(self, message, receipt, current):
        self.displayed(current)
        self.reloading = True
        try:
            self.page.reload()
        finally:
            self.reloading = False
        self.select()
        self.displayed(current)
        for field, value in (("state", "unknown"), ("operation", "save"), ("command", message["command"]),
                             ("revision", message["revision"])):
            self.expect(self.storage).to_have_attribute("data-" + field, value)
        self.expect(self.storage.locator("#designerPendingId")).to_have_text(message["command"])
        self.expect(self.storage.locator("#designerProof")).to_be_hidden()
        self.expect(self.storage.locator("#designerReceipt")).to_be_enabled()
        require(self.requests == [message], "Reload retried save or queried its receipt automatically")
        self.check("02-save-reloaded")
        query = lookup(message)
        data, actual = self.send(query, "pass")
        require(data == query and actual == dict(receipt, replayed=True) and self.requests == [message, query],
                "Expected one save and one exact read-only receipt request")
        self.displayed(current)
        self.check("03-save-recovered")
        return actual


def lost_save(args, base, files):
    # A fresh project starts without History.xml. Its only save point must
    # survive both the page reload and the explicit receipt lookup unchanged.
    original, copies = base / "desktop-01" / "Fig5", base / "copies"
    with desktop(args, base, {**files, "attachment.bin": ATTACHMENT}) as (api, key), ExitStack() as ui:
        state = update(api, api.inspect(key), 0.5)
        options = argparse.Namespace(browser=args.browser, out=args.out and args.out / "save-recovery")
        browser = Storage(ui, options, api, key)
        require(not (original / "History.xml").exists(), "Unexpected save before confirmation")
        with browser.page.expect_response(lambda r: r.url == api.session.url + "api/designer"
                                          and r.request.method == "POST"
                                          and r.request.post_data_json.get("action") == "save") as delivered:
            message, receipt = browser.submit(state, "save", "unknown")
        require(delivered.value.status == 503 and delivered.value.json() == {"ok": False, "error": "outcome_unknown"},
                "Browser did not receive an uncertain save outcome")
        proof(state, message, receipt, original)
        current = after_write(api, state, False)
        saved = snapshot(original, copies)
        recovered = browser.reload_save(message, receipt, current)
        require(api.inspect(key) == current and snapshot(original, copies) == saved and not any(copies.iterdir()),
                "Recovering a save receipt changed the live revision or rewrote project files")
        proof(state, message, recovered, original, replayed=True)


def exercise(args, base, api, key):
    original, copies = base / "desktop-01" / "Fig5", base / "copies"
    initial = api.inspect(key)
    verify_state(initial, 1, False)
    before = snapshot(original, copies)
    unknown = operation(initial, "save")
    api.conflict(lookup(unknown), "receipt_missing")
    for request in (unknown, operation(initial, "copy"), lookup(unknown)):
        api.post(dict(request, pid=str(int(initial["pid"]) + 1)), reject=503)
        api.post(dict(request, destination="other"), reject=400)
    state = update(api, initial, 0.5)
    for action in ("save", "copy"):
        api.conflict(operation(initial, action), "revision_conflict")
    require(snapshot(original, copies) == before and not any(copies.iterdir()), "Rejected write reached disk")

    with ExitStack() as ui:
        browser = Storage(ui, args, api, key) if args.browser else None
        if browser:
            state = browser.cancel_and_invalidate(state)
            require(snapshot(original, copies) == before, "Confirmation submitted an unapproved write")
            save, saved = browser.submit(state, "save")
        else:
            save = operation(state, "save")
            saved = api.post(save)
        proof(state, save, saved, original)
        clean = after_write(api, state, False)
        saved_files = snapshot(original)
        require(not any(copies.iterdir()), "Save created a copy")
        api.conflict(edit(state, 0.625), "revision_conflict")
        require(api.post(save) == dict(saved, replayed=True), "Missing original receipt on replay")
        api.conflict(dict(save, action="copy"), "command_conflict")
        require(snapshot(original) == saved_files and api.inspect(key) == clean,
                "Replaying save rewrote the project")

        pending = update(api, clean, 0.75)
        if browser:
            copy, delivered = browser.submit(pending, "copy", "drop")
        else:
            copy = operation(pending, "copy")
            lose_reply(api, copy)
        folder = copies / ("NM-" + copy["command"])
        copied = after_write(api, pending, True)
        require(snapshot(original) == saved_files and list(copies.iterdir()) == [folder],
                "Copy changed the original or created extra destinations")
        if browser:
            proof(pending, copy, delivered, folder)
        frozen = snapshot(original, copies)
        api.conflict(edit(pending, 0.625), "revision_conflict")
        later = update(api, copied, 0.875)
        if browser:
            browser.recover(copy, delivered, later)
        require(snapshot(original, copies) == frozen, "Reading a receipt wrote to disk")

        # An external edit conflicts with saving the original. Neither the
        # live unsaved model nor earlier acknowledgements may be discarded.
        (original / "README.md").write_bytes(b"Changed outside NeuroModeler\n")
        changed = snapshot(original, copies)
        if browser:
            _, rejected = browser.submit(later, "save", "conflict")
            require(rejected == {"ok": False, "error": "disk_conflict", "id": key,
                                 "pid": later["pid"], "version": 1}, "Wrong disk conflict")
        else:
            api.conflict(operation(later, "save"), "disk_conflict")
        require(api.inspect(key) == later and snapshot(original, copies) == changed, "Conflict changed data")

    stop(api.session.manager)
    api.session.api(status=503)
    api.session.start_manager()
    api.online()
    receipt = api.post(lookup(copy))
    proof(pending, copy, receipt, folder, replayed=True)
    require(api.post(copy) == receipt and api.post(lookup(save)) == dict(saved, replayed=True),
            "Dispatcher restart lost the specific original receipts")
    require(api.inspect(key) == later and snapshot(original, copies) == changed
            and list(copies.iterdir()) == [folder], "Replay replaced a newer edit or duplicated a write")

    # Exporting a new copy remains possible, without rebasing the original.
    rescue = operation(later, "copy")
    rescued = api.post(rescue)
    second = copies / ("NM-" + rescue["command"])
    proof(later, rescue, rescued, second)
    current = after_write(api, later, True)
    versions = (initial, state, clean, pending, copied, later, current)
    require(len({s["revision"] for s in versions}) == len(versions), "A spent revision was reused")
    recovered = snapshot(original, copies)
    preserved = {path: info for path, info in recovered.items() if second not in path.parents}
    require(preserved == changed and set(copies.iterdir()) == {folder, second},
            "Recovery export changed the original or the first copy")
    api.conflict(operation(current, "save"), "disk_conflict")
    require(api.inspect(key) == current and snapshot(original, copies) == recovered,
            "Export silently rebased the original")
    documents(original, 0.5, 1)
    require(documents(folder, 0.75, 2) == receipt["sha256"], "First copy changed during recovery")
    return folder, current


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "dispatcher", "console", "gui", "project"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    for name in ("portal", "dispatcher", "console", "gui", "project"):
        setattr(args, name, getattr(args, name).resolve(strict=True))
    require(b"NMSDK_PORTAL_COPIES" in args.gui.read_bytes(), "GUI lacks isolated copy support")
    files = fig5(args.project)
    with tempfile.TemporaryDirectory(prefix="nm-save-") as directory:
        root = Path(directory).resolve()
        base = root / "writer"
        with desktop(args, base, {**files, "attachment.bin": ATTACHMENT}) as (api, key):
            folder, current = exercise(args, base, api, key)
        # Open only the seven persisted documents. Neither the old project
        # nor the copy's original location is available to this new process.
        exported = {name: (folder / name).read_bytes() for _, name in FILES}
        base.rename(root / "detached")
        with desktop(args, root / "reader", exported) as (api, key):
            reopened = api.inspect(key)
            verify_state(reopened, 0.75, False)
            require(reopened["project"] != current["project"] and reopened["id"] != current["id"],
                    "Independent designer reused an old opening")
        if args.browser:
            lost_save(args, root / "save-recovery", files)
    require(fig5(args.project) == files, "Original Fig5 files changed")
    checks = ["wrong PID", "missing receipt", "stale revisions", "save and readback",
              "seven-file digest", "lost reply", "late receipt", "dispatcher restart",
              "idempotent save and copy", "no duplicate history", "newer edits preserved",
              "disk conflict", "independent recovery copy", "reopen without original", "empty queue"]
    if args.browser:
        checks += ["explicit confirmation", "stale confirmation cancelled",
                   "invalid receipt refused", "explicit receipt recovery", "save outcome unknown after commit",
                   "save receipt after reload", "one write and one save point"]
    print(json.dumps({"status": "passed", "browser": args.browser, "gui_sha256": sha(args.gui),
                      "checks": checks}, indent=2))


if __name__ == "__main__":
    main()
