"""Live laboratory -> explicitly selected local course diary. No synthetic credit in the live test."""
import argparse
from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
import urllib.error
import urllib.request
import uuid

from playwright.sync_api import expect, sync_playwright

from desktop_integration import DesktopTemp, environment, fig5
from dispatch_integration import Session, require, until
from lab_session import checkpoint, rows, start_lab

STORAGE = "NeuroModeler.course.v1"
BUTTON = '#instances [data-action="practice"]'
LINE = '#nativeEvidenceRows li'
SAVE = '#nativeImport'


def diary(page):
    return page.evaluate("k => JSON.parse(localStorage.getItem(k))", STORAGE)


def raw(session, key, pid, **overrides):
    query = dict(action="labEvidence", id=key, pid=pid, nonce=str(uuid.uuid4()))
    query.update(overrides)
    req = urllib.request.Request(session.url + "api/lab", data=json.dumps(query).encode(), headers={
        "Origin": session.url.rstrip("/"), "X-NeuroModeler": "portal", "Content-Type": "application/json"})
    try:
        response = session.http.open(req, timeout=8)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        if response.code == 400:
            require(response.read().strip() == b"400 Bad Request", "Unexpected HTTP error body")
            return 400, None
        payload = json.load(response)
        if response.code == 200:
            require(payload == dict(ok=True, version=1, operation="labEvidence", id=query["id"],
                                    pid=query["pid"], nonce=query["nonce"], evidence=payload.get("evidence")),
                    "Mismatched live receipt")
        else:
            require(payload.get("ok") is False and "evidence" not in payload, "Records leaked on refusal")
        return response.code, payload.get("evidence")


def ui(browser, stack, session, record, errors, width=1180):
    context = browser.new_context(viewport=dict(width=width, height=800))
    stack.callback(context.close)
    page = context.new_page()
    page.set_default_timeout(6000)
    page.on("pageerror", lambda error: errors.append(str(error)))

    def request(req):
        if req.url == session.url + "api/lab" and req.method == "POST":
            data = req.post_data_json
            if data.get("action") == "labEvidence":
                record.append(data)
    page.on("request", request)
    return page


def live(args, base, stack, browser, session, instances, errors):
    known = {}
    key, steps, _ = start_lab(stack, args, instances, fig5(args.project), known,
                              mode="course-series" if args.series else "course-lab", language="ru")
    proc = known[key][0]
    pid = str(proc.pid)
    until(lambda: rows(session).get(key, {}).get("connection") == "online", 12)
    require(raw(session, key, pid) == (200, []), "Opening a window created a record")
    require(raw(session, key, str(proc.pid + 1))[0] != 200, "Misdirected request accepted")
    require(raw(session, key, pid, path="unused")[0] != 200, "Unexpected file field accepted")
    mark, done = ("05-repeat", "06-exit") if args.series else ("11-read", "12-exit")
    qt = checkpoint(steps, proc, mark, "01-measure")
    expected = qt["evidence" if args.series else "rows"]
    topics = ["07"] if args.series else ["01", "02", "04", "06"]
    require([e["topic"] for e in expected] == topics, "Unexpected native observations")
    require(raw(session, key, pid) == (200, expected), "GUI and live HTTP disagree")
    row = rows(session)[key]
    require("evidence" not in json.dumps(row) and "proofKey" not in json.dumps(row), "Private discovery fields")
    sent = []
    page = ui(browser, stack, session, sent, errors)
    try:
        page.goto(session.url + "#control")
        button = page.locator(BUTTON)
        expect(button).to_be_enabled()
        require(not sent and diary(page) is None, "Background request or write on discovery")
        button.click()
        expect(page.locator(LINE)).to_have_count(len(expected))
        require(len(sent) == 1 and diary(page) is None, "Preview changed the diary")
        require(page.locator(LINE).evaluate_all("x => x.map(r=>r.dataset.topic)") == topics,
                "Preview order differs from the window")
        if args.out:
            page.locator("#nativePractice").screenshot(path=args.out / "preview.png")
        page.locator(SAVE).click()
        expect(page.locator("#nativePracticeNote")).to_contain_text("добавлено записей")
        state = diary(page)
        require(not state["attempts"] and not state["drafts"] and state["evidence"] == expected[::-1],
                "Local diary differs from observations")
        require(len(sent) == 2 and sent[0]["nonce"] != sent[1]["nonce"], "Second check not independent")
        button.click()
        expect(page.locator(LINE + '[data-fresh=false]')).to_have_count(len(expected))
        expect(page.locator(SAVE)).to_be_hidden()
        page.locator("#nativeCancel").click()
        require(len(sent) == 3 and diary(page) == state and all(
            item == dict(action="labEvidence", id=key, pid=pid, nonce=str(uuid.UUID(item["nonce"])))
            for item in sent), "Duplicate or misaddressed check")
        page.goto(session.url + "#course/" + topics[0])
        expect(page.locator('#coursePractice [data-skill=desktop][data-status=verified]')).to_be_visible()
        expect(page.locator('#coursePractice [data-skill=browser][data-status=verified]')).to_have_count(0)
        if args.out:
            page.locator("#coursePractice").screenshot(path=args.out / "practice.png")
        page.goto(session.url + "#course")
        page.locator("#courseReset").click()
        page.locator("#courseForget").click()
        page.goto(session.url + "#control")
        page.reload()
        expect(page.locator(BUTTON)).to_be_enabled()
        require(diary(page) is None and len(sent) == 3, "Restoration after clearing")
        require(raw(session, key, pid) == (200, expected), "Diary action changed native state")
    except Exception:
        if args.out:
            page.screenshot(path=args.out / "failure.png")
        print("Browser diagnostics", errors, page.locator("#nativePracticeNote").all_text_contents())
        raise
    finally:
        if proc.poll() is None:
            (steps / done).touch(exist_ok=False)
    require(proc.wait(timeout=15) == 0, "Qt laboratory did not close normally")
    require(raw(session, key, pid)[0] != 200, "Closed window answered")
    page.close()
    return row, expected, dict(topics=topics, previews=2, explicitWrites=1, repeatWrites=0,
                               automaticReads=0, automaticWrites=0, liveRequests=len(sent))


def faults(args, stack, browser, session, instance, evidence, errors):
    """Fault injection is isolated from both the real Qt window and its browser storage."""
    calls, state, checks = [], {"fault": ""}, []
    page = ui(browser, stack, session, calls, errors, width=320)
    page.route("**/api/instances", lambda route: route.fulfill(json={"ok": True, "instances": [instance]}))

    def inject(route):
        q = route.request.post_data_json
        kind = state["fault"]
        if kind == "legacy":
            return route.fulfill(status=503, json={"ok": False, "error": "unavailable"})
        items = deepcopy(evidence)
        reply = dict(ok=True, version=1, operation="labEvidence", id=q["id"], pid=q["pid"],
                     nonce=q["nonce"], evidence=items)
        if kind == "nonce":
            reply["nonce"] = str(uuid.uuid4())
        if kind == "pid":
            reply["pid"] = str(int(q["pid"]) + 1)
        if kind == "source":
            items[0].update(skill="browser", interface="browser", action="archive-source")
        if kind == "private":
            items[-1]["path"] = "unused"
        if kind == "duplicate":
            items.append(items[-1])
        if kind == "order":
            items[0]["completedAt"] = items[-1]["completedAt"] + 1
        if kind == "limit":
            items *= 33
        if kind == "changed":
            items.pop(0)
        route.fulfill(json=reply)

    page.route("**/api/lab", inject)
    page.goto(session.url + "#control")
    button = page.locator(BUTTON)
    note = page.locator("#nativePracticeNote")
    for kind in ("legacy", "nonce", "pid", "source", "private", "duplicate", "limit", "order"):
        state["fault"] = kind
        button.click()
        expect(note).to_contain_text("Не удалось")
        expect(page.locator(LINE)).to_have_count(0)
        expect(page.locator(SAVE)).to_be_hidden()
        require(diary(page) is None and len(calls) == len(checks) + 1, "Rejected preview changed diary")
        checks.append(kind)
    state["fault"] = ""
    button.click()
    expect(page.locator(SAVE)).to_be_enabled()
    expect(page.locator(SAVE)).to_be_visible()
    require(page.locator("#nativePractice").evaluate("n => n.scrollWidth <= n.clientWidth"),
            "Preview overflow at 320px")
    if args.out:
        page.locator("#nativePractice").screenshot(path=args.out / "narrow.png")
    state["fault"] = "changed"
    page.locator(SAVE).click()
    expect(note).to_contain_text("Журнал не изменён")
    require(diary(page) is None, "Changed batch was written")
    checks.append("changed")
    state["fault"] = ""
    other = page.context.new_page()
    other.goto(session.url + "#course")
    other.evaluate("k=>localStorage.setItem(k,JSON.stringify({version:1,drafts:{},attempts:{},evidence:[]}))",
                   STORAGE)
    button.click()
    expect(page.locator(SAVE)).to_be_visible()
    count = len(calls)
    other.locator("#courseReset").click()
    other.locator("#courseForget").click()
    expect(page.locator("#nativePractice")).to_be_hidden()
    require(len(calls) == count and diary(page) is None, "Restored diary from the previous preview")
    checks.append("otherTabClear")
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("gui", "console", "portal", "dispatcher", "project", "driver"):
        parser.add_argument("--" + key, type=lambda s: Path(s).resolve(strict=True), required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--browser", choices=("chromium", "firefox"), required=True)
    parser.add_argument("--series", action="store_true")
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    errors = []
    with DesktopTemp(prefix="nm-diary-") as tmp, ExitStack() as stack:
        base = Path(tmp).resolve()
        instances = base / "instances"
        for directory in (instances, base / "ipc"):
            directory.mkdir(mode=0o700)
        session = Session(base, args.portal, args.dispatcher, args.console, args.project)
        session.env = environment(base, instances)
        stack.callback(session.close)
        session.start_manager()
        session.start_web()
        playwright = stack.enter_context(sync_playwright())
        browser = getattr(playwright, args.browser).launch(headless=True)
        stack.callback(browser.close)
        instance, evidence, measured = live(args, base, stack, browser, session, instances, errors)
        rejected = [] if args.series else faults(args, stack, browser, session, instance, evidence, errors)
        require(not errors, f"Browser errors: {errors}")
        report = {"browser": args.browser, "version": browser.version, "live": measured,
                  "faultInjection": rejected, "pageErrors": errors}
    body = json.dumps(report, indent=2, ensure_ascii=False)
    if args.out:
        (args.out / "native-import.json").write_text(body + "\n", encoding="utf-8")
    print(body)


if __name__ == "__main__":
    main()
