"""Exercise browser consent, delivery, recovery and the optional full Iris2022 calculation."""
import argparse
import json
from pathlib import Path
from copy import deepcopy
import tempfile
import time
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from browser_iris import KEY
from dispatch_integration import read, require, sha, stop, until
from iris_http import IrisSession, api, wait
from iris_protocol import PROFILE, ARCHIVE


def check_disagreement(page, status):
    """Render a deliberately altered, synthetic reply. Never post it or create a solver record."""
    fake = deepcopy(status)
    stages = read(ARCHIVE)["authorRecords"]
    bits = list(stages[3]["bits"])
    first, second = bits.index("1", 50, 100), bits.index("0", 50, 100)
    bits[first], bits[second] = bits[second], bits[first]
    stages[3]["bits"] = "".join(bits)
    stages[4]["D"][0] += 1
    stages[4]["S"][1] += 1
    fake["run"].update(stages=stages, partial=0, state="completed", receiptSha256="f"*64)

    def simulate(route):
        require(route.request.method == "GET", "Comparison must be read only")
        route.fulfill(json=fake)

    url = "**/api/iris2022"
    page.route(url, simulate)
    try:
        page.locator("#irisRefresh").click()
        expect(page.locator("#irisVerdict")).to_contain_text("на 0 из 14 этапов")
        expect(page.locator("#irisVerdict")).to_contain_text("в ответах 2 из 2 100, в структуре 2 из 140")
        expect(page.locator("#irisRows > details[data-match=false]")).to_have_count(2)
        rows = page.locator("#irisRows > details")
        expect(rows.nth(3)).to_contain_text("№ "+", ".join(map(str, sorted([first+1, second+1]))))
        expect(rows.nth(4)).to_contain_text("D1 (")
        expect(rows.nth(4)).to_contain_text("S2 (")
    finally:
        page.unroute(url, simulate)
    page.locator("#irisRefresh").click()
    expect(page.locator("#irisRunComparison")).to_be_hidden()
    expect(page.locator("#irisRunState")).to_contain_text("остановлена")


def check_completed_restart(page, s, row, message):
    """Check that the last verdict disappears offline and returns for the original receipt."""
    find = page.locator
    key = row["id"]
    root = s.home / "iris2022"
    folder = root / key
    require(row["state"] == "completed" and message["command"] == key and
            read(folder / "request.json")["command"] == message, "Unexpected completed series")

    def snapshot():
        return {p.relative_to(root).as_posix(): (sha(p), p.stat().st_mtime_ns)
                for p in root.rglob("*") if p.is_file()}

    def confirmed():
        expect(find("#irisRunComparison")).to_be_visible(timeout=32000)
        expect(find("#irisRunId")).to_have_text(key)
        expect(find("#irisRows > details[data-match=true]")).to_have_count(14)
        expect(find("#irisVerdict")).to_contain_text("Совпали все 14")
        for field in ("profile", "engine", "receipt"):
            expect(find("#iris" + field.title() + "Hash")).to_have_text(row[field + "Sha256"])

    confirmed()
    until(lambda: not (folder / "supervisor.lock").exists() and not (folder / "console.lock").exists(), 20)
    before = snapshot()
    require(before[key + "/receipt.json"][0] == row["receiptSha256"], "Unexpected receipt")
    stop(s.manager)
    find("#irisRefresh").click()
    expect(find("#irisRunIssue")).to_be_visible(timeout=32000)
    expect(find("#irisRunComparison")).to_be_hidden()
    expect(find("#irisRunData")).to_be_hidden()
    expect(find("#irisRunState")).to_contain_text("не подтверждено")
    expect(find("#irisStart")).to_be_hidden()
    expect(find("#irisRetry")).to_be_hidden()
    s.start_manager()
    find("#irisRefresh").click()
    confirmed()
    ack = api(s, message)
    require(ack == dict(ok=True, queue=message["queue"], id=key), "Late submission lost its ID")
    require(api(s)["run"] == row, "Restart or duplicate submission changed the series")
    page.reload()
    expect(find("#irisLesson")).to_be_visible()
    if not find("#irisReproduce").evaluate("n=>n.open"):
        find("#irisReproduce > summary").click()
    confirmed()
    require(snapshot() == before, "Restart or duplicate submission changed the stored files")
    return dict(id=key, receiptSha256=row["receiptSha256"], offlineHidden=True, unchanged=True,
                reload=True, files=len(before), acknowledgement=ack,
                outputs={name: before[key + "/Iris2022/" + name][0]
                         for name in (f"output_data{i}.txt" for i in range(1, 15))})


def check(session, args):
    s = session
    s.manager_args.extend(["--iris2022", args.profile.resolve()])
    s.start_manager()
    s.start_web()
    messages, issues, shots = [], [], {}
    drop = True
    with sync_playwright() as pw:
        browser = getattr(pw, args.browser).launch(headless=True)
        context = browser.new_context(locale="ru-RU", viewport={"width": 1360, "height": 900})
        context.on("weberror", lambda event: issues.append(str(event.error)))

        def monitor(route):
            nonlocal drop
            req = route.request
            if req.url.startswith(s.url):
                if req.method == "GET":
                    route.continue_()
                    return
                if req.method == "POST" and urlsplit(req.url).path == "/api/iris2022":
                    msg = req.post_data_json
                    messages.append(msg)
                    if msg["action"] == "irisStart":
                        s.submitted.add(msg["command"])
                    if drop:
                        # Commit once, lose the response to the browser, then retry with the same UUID.
                        drop = False
                        response = route.fetch(timeout=32000)
                        require(response.ok and response.json()["id"] == msg["command"], "Start not accepted")
                        response.dispose()
                        route.abort()
                    else:
                        route.continue_()
                    return
            issues.append(f"{req.method} {req.url}")
            route.abort()

        context.route("**/*", monitor)
        page = context.new_page()
        page.set_default_timeout(32000)
        find = page.locator

        def capture(width, name):
            page.set_viewport_size(dict(width=width, height=800))
            find("#irisLive").scroll_into_view_if_needed()
            bad = page.evaluate("""() => [...document.querySelectorAll(
                '#irisLive, #irisLive :is(button,p,summary,progress)'
            )].filter(e => {
                const r=e.getBoundingClientRect();
                return r.width && (r.left < -1 || r.right > innerWidth+1 || e.scrollWidth > e.clientWidth+1);
            }).map(e=>e.id || e.tagName)""")
            require(not bad, f"Controls do not fit at {width}: {bad}")
            if args.out:
                path = args.out / f"{name}-{width}.png"
                find("#irisLive").screenshot(path=path)
                shots[path.name] = sha(path)

        def open_lesson():
            page.goto(s.url + "#iris2022")
            expect(find("#irisLesson")).to_be_visible(timeout=12000)
            find("#irisReproduce > summary").click()

        open_lesson()
        require(page.evaluate("""() => {
            const ids=Array.from(document.querySelectorAll('[id]'), n=>n.id);
            return new Set(ids).size===ids.length;
        }"""), "Duplicate page IDs")
        expect(find("#irisComparison")).to_be_visible()
        find("#irisStart").click()
        expect(find("#irisPlan")).to_be_focused()
        capture(320, "consent")
        find("#irisDismiss").click()
        require(not messages and api(s)["run"] is None, "A navigation or dismissed prompt launched a job")
        find("#irisStart").click()
        find("#irisCommit").click()
        expect(find("#irisRunIssue")).to_contain_text("неизвестен", timeout=32000)
        find("#irisRetry").click()
        expect(find("#irisStop")).to_be_visible(timeout=32000)
        require(len(messages) == 2 and messages[0] == messages[1], "Retry changed command")
        key = messages[0]["command"]
        folder = s.home / "iris2022" / key
        require(messages[0]["after"] == "" and messages[0]["queue"] == api(s)["queue"], "Unexpected initial command")
        expect(find("#irisRunId")).to_have_text(key)
        wait(s, key, {"running"})
        until(lambda: (folder/"EventsLog").is_dir() and (folder/"console.lock").exists(), 20)
        print("Browser confirmed", key, flush=True)
        capture(320, "live")
        find("#irisStop").click()
        expect(find("#irisConfirm")).to_be_visible()
        before = int(find("#irisProgress").get_attribute("value"))
        stop(s.manager)
        find("#irisRefresh").click()
        expect(find("#irisRunIssue")).to_be_visible(timeout=32000)
        expect(find("#irisRunState")).to_contain_text("не подтверждено")
        for suffix in ("RunData", "RunComparison", "Confirm", "Start", "Stop", "Retry"):
            expect(find("#iris" + suffix)).to_be_hidden()
        s.start_manager()
        # The same page must recover through polling, without a click or resubmission.
        expect(find("#irisStop")).to_be_visible(timeout=32000)
        expect(find("#irisRunId")).to_have_text(key)
        expect(find("#irisRunData")).to_be_visible()
        for suffix in ("RunIssue", "RunComparison", "Confirm"):
            expect(find("#iris" + suffix)).to_be_hidden()
        after = int(find("#irisProgress").get_attribute("value"))
        require(before <= after < 2100 and len(messages) == 2, "Lost progress or unsolicited command")
        page.reload()
        expect(find("#irisLesson")).to_be_visible()
        if not find("#irisReproduce").evaluate("n=>n.open"):
            find("#irisReproduce > summary").click()
        find("#irisRefresh").click()
        expect(find("#irisRunId")).to_have_text(key)
        find("#irisStop").click()
        find("#irisDismiss").click()
        require(len(messages) == 2 and api(s)["run"]["state"] == "running", "Dismissal stopped job")
        capture(1360, "live")
        report = dict(browser=args.browser, id=key, queue=messages[0]["queue"], messages=messages,
                      liveReconnect=dict(before=before, after=after, confirmationCleared=True),
                      dispatcher=sha(s.dispatcher), portal=sha(s.portal), engine=sha(s.console), screenshots=shots)
        if args.full:
            start = time.monotonic()
            last = -1
            while True:
                row = api(s)["run"]
                require(row["id"] == key and row["state"] in ("running", "completed"), f"Invalid state {row['state']}")
                count = 150*len(row["stages"]) + row["partial"]
                require(last <= count <= 2100, f"Regressed from {last} to {count}")
                if count//150 != last//150:
                    print("Complete stages", count//150, flush=True)
                last = count
                if row["state"] == "completed":
                    break
                require(time.monotonic()-start < 21600, "Full experiment timeout")
                page.wait_for_timeout(3000)
            require(row["receiptSha256"] == sha(folder/"receipt.json") and
                    row["stages"] == read(ARCHIVE)["authorRecords"], "Reconstruction changed")
            find("#irisRefresh").click()
            expect(find("#irisVerdict")).to_contain_text("Совпали все 14", timeout=15000)
            expect(find("#irisRows > details[data-match=true]")).to_have_count(14)
            expect(find("#irisProgress")).to_have_attribute("value", "2100")
            expect(find("#irisReceiptHash")).to_have_text(row["receiptSha256"])
            find("#irisRows > details").nth(5).locator("summary").click()
            expect(find("#irisRows > details").nth(5)).to_contain_text("№ 61 — 1")
            find("#irisRunComparison > details > summary").click()
            capture(320, "result")
            capture(1360, "result")
            report["completedRestart"] = check_completed_restart(page, s, row, messages[0])
            require(len(messages) == 2, "Unrequested launch")
            report.update(elapsed=time.monotonic()-start, run=row)
        else:
            find("#irisStop").click()
            find("#irisCommit").click()
            cancelled = wait(s, key, {"cancelled"})
            find("#irisRefresh").click()
            expect(find("#irisRunState")).to_contain_text("остановлена")
            expect(find("#irisRunComparison")).to_be_hidden()
            require(len(messages) == 3 and messages[-1]["id"] == key and
                    messages[-1]["action"] == "irisCancel" and messages[-1]["command"] != key, "Wrong stop")
            require(not cancelled["stages"] and cancelled["receiptSha256"] is None, "Partial credit")
            capture(390, "stopped")
            check_disagreement(page, api(s))
            report.update(run=cancelled, synthetic=dict(changedAnswers=2, changedStructure=2, changedTotals=0))
        expect(find("#irisComparison")).to_be_visible()
        expect(find("#irisState")).to_be_visible()
        expect(find("#irisCount")).to_have_text("0 из 4")
        require(page.evaluate("k=>localStorage.getItem(k)", KEY) is None, "Calculation credited lesson")
        require(len(list((s.home/"iris2022").glob("*/request.json"))) == 1, "Duplicate jobs created")
        require(not issues, str(issues))
        browser.close()
        report.update(status="passed")
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "dispatcher", "console", "project"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=PROFILE)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--browser", choices=("chromium", "firefox"), required=True)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    require(not args.full or args.out, "Use --out to retain the complete experiment")
    with tempfile.TemporaryDirectory(prefix="nm-iris-ui-") as tmp:
        base = Path(tmp).resolve()
        if args.out:
            base = args.out = args.out.resolve()
            require(all(p.resolve() not in base.parents for p in (args.profile, args.project)), "Select a separate folder")
            base.mkdir(parents=True, exist_ok=False)
        session = IrisSession(base, args.portal.resolve(), args.dispatcher.resolve(),
                              args.console.resolve(), args.project.resolve())
        try:
            report = check(session, args)
        finally:
            session.close()
        (base/"iris-browser.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
        print(args.browser, "Iris2022 checks passed")


if __name__ == "__main__":
    main()
