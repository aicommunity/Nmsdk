"""Engineering rehearsal only. No participant records or automatic skill credits."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import shutil

from playwright.sync_api import expect

from desktop_integration import DesktopTemp, environment, fig5, launch
from dispatch_integration import Session, read, require, sha, submit
from live_designer import step
from native_browser import NativeBrowser
from schedule_clients import add
from schedule_delivery import counters, interactive, paused
from transfer_check import ROOT, ROW, SHEETS, check_materials, expected
from transfer_reference import measure


def send(browser, commands):
    page = browser.page
    page.locator("#startInteractive").set_checked(bool(commands))
    if not commands:
        page.locator("#startPaused").uncheck()
    _, reply = browser._click(page.locator("#submitRun"), interactive() if commands else submit())
    key = reply["id"]
    if commands:
        paused(browser.session, key, 0)
        expect(browser._row(key)).to_have_attribute("data-state", "paused", timeout=15000)
        for count, (tick, value) in enumerate(commands, 1):
            add(browser, key, tick, value, count)
            paused(browser.session, key, count)
        browser.resume(key)
    return key


def readings(panel, edge, rows):
    # Reach the other pulse as well, even when it has no command in the journal.
    panel.locator('[data-run-zoom="all"]').click()
    cursor = panel.locator("#runCursor")
    box = cursor.bounding_box()
    cursor.click(position={"x": box["width"] * edge / 3199, "y": box["height"] / 2})
    distance = edge - 1 - int(cursor.input_value())
    require(abs(distance) < 160, "Slider did not reach the pulse")
    for _ in range(abs(distance)):
        cursor.press("ArrowRight" if distance > 0 else "ArrowLeft")
    for tick in range(edge - 1, edge + 9):
        if tick != edge - 1:
            cursor.press("ArrowRight")
        expect(panel.locator("#runTick")).to_have_text(str(tick))
        expect(panel.locator("#runMoment")).to_have_text(f"{(tick+1)/8:.3f} мс".replace(".", ","))
        signal = panel.locator("#runSignal")
        expect(signal).to_be_visible()
        expect(signal).to_have_text(f"{rows[tick][8]:g}".replace(".", ","))


def inspect(browser, key, name, plan, original=None):
    s = browser.session
    row = s.wait(key, "completed")
    if plan["commands"]:
        require(counters(row) == (2, 2, 2), "Missing schedule confirmation or application")
    folder = s.run_dir(key)
    receipt = sha(folder / "receipt.json")
    trace = folder / "output/trace.bin"
    rows = list(ROW.iter_unpack(trace.read_bytes()))
    observed = measure(rows, plan)
    node = browser._row(key)
    expect(node).to_have_attribute("data-state", "completed", timeout=30000)
    with browser.page.expect_response(s.url + f"api/runs/{key}/result") as response:
        node.locator('[data-action="result"]').click()
    result = response.value.json()
    require(result["id"] == key and result["receiptSha256"] == receipt == row["receiptSha256"]
            and result["data"]["samples"] == list(map(list, rows)), "Browser and local trace differ")
    panel = browser.page.locator("#runResult")
    expect(panel).to_be_visible()
    expect(panel).to_have_attribute("data-run-id", key)
    expect(panel).to_have_attribute("data-receipt", receipt)
    require(result["matchesArchive"] is plan["matchesArchive"], "Archive comparison mismatch")
    expect(panel.locator("#runMatch")).to_have_attribute("data-match", str(plan["matchesArchive"]).lower())
    if original:
        require(row["initiatedBy"] == "window" and sha(trace) == original["trace"], "Wrong window replay")
        expect(panel).to_have_attribute("data-replay-of", original["id"])
        expect(panel).to_have_attribute("data-original-receipt", original["receiptSha256"])
        expect(panel.locator("#runComparison")).to_contain_text("совпали")
    else:
        expect(panel.locator("#runComparison")).to_be_hidden()
    changes = panel.locator("#runChanges > li")
    expect(changes).to_have_count(len(plan["commands"]))
    previous = 1
    for i, (tick, value) in enumerate(plan["commands"]):
        item = changes.nth(i)
        expect(item).to_have_attribute("data-actor", "replay" if original else "browser")
        expect(item.locator("strong")).to_have_text(f"{previous:g} → {value:g}".replace(".", ","))
        expect(item.locator("button")).to_contain_text(f"Такт {tick} · {tick/8:.3f} мс".replace(".", ","))
        item.locator("button").click()
        expect(panel.locator("#runTick")).to_have_text(str(tick))
        previous = value
    for edge, _ in SHEETS.values():
        readings(panel, edge, rows)
    panel.locator("#runEventPanel summary").click()
    markers = sorted((tick, model) for model in ("CSNM", "IaF") for tick in observed[model])
    events = panel.locator("#runEvents > li")
    expect(events).to_have_count(len(markers))
    for i, (tick, model) in enumerate(markers):
        button = events.nth(i).locator("button")
        expect(button).to_contain_text(model)
        button.click()
        expect(panel.locator("#runTick")).to_have_text(str(tick))
    if browser.observer.out:
        panel.screenshot(path=str(browser.observer.out / (name + ".png")))
    browser.check()
    return dict(observed, id=key, receiptSha256=receipt, trace=sha(trace),
                replayOf=result.get("replayOf"), originalReceipt=result.get("originalReceiptSha256"),
                matchesArchive=result["matchesArchive"], actor=row.get("initiatedBy", "browser"))


def rehearse(args):
    check_materials(ROOT)
    with DesktopTemp(prefix="nm-tr-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances = base / "instances"
        for folder in (instances, base / "ipc", base / "copies"):
            folder.mkdir(mode=0o700)
        files = fig5(args.project)
        s = Session(base, args.portal, args.dispatcher, args.console, args.project)
        s.env = environment(base, instances)
        stack.callback(s.close)
        s.start_manager()
        s.start_web()
        browser = NativeBrowser(stack, args, s)
        expect(browser.page.locator("#connection")).to_have_attribute("data-state", "online", timeout=15000)
        require(not s.api()["runs"], "Expected empty queue")
        plans = expected()
        runs = {}
        for case in ("fixed", *(args.sheet + suffix for suffix in ("ab" if args.sheet == "F" else "ba"))):
            key = send(browser, plans[case]["commands"])
            runs[case] = inspect(browser, key, case, plans[case])

        case = args.sheet + "b"
        original = runs[case]
        known = {}
        identity = launch(stack, args.driver, instances, files, known, live=True, copies=base / "copies")
        driver = known[identity][0]
        steps = base / "desktop-01/steps"
        (steps / "transfer.json").write_text(json.dumps(original), encoding="utf-8")
        for marker in ("russian.flag", "transfer.flag"):
            (steps / marker).touch(exist_ok=False)
        step(steps, driver, "queue.flag", "32-paused")
        key = read(steps / "32.json")["acceptedId"]
        expect(browser._row(key)).to_have_attribute("data-state", "paused", timeout=15000)
        browser.resume(key)
        step(steps, driver, "33-resumed", "33-verified")
        if args.out:
            for n in ("31", "32", "33"):
                shutil.copyfile(steps / (n+".png"), args.out / ("Qt-"+n+".png"))
        runs["replay"] = inspect(browser, key, "replay", plans[case], original)
        require(len(s.api()["runs"]) == len({r["id"] for r in runs.values()}) == 4 and
                sha(s.run_dir(original["id"]) / "receipt.json") == original["receiptSha256"] and
                fig5(args.project) == files, "Duplicate run or modified original")
        return dict(sheet=args.sheet, browser=args.browser, runs=runs, humanObservation=False,
                    automaticCredit=False, binaries={k:sha(getattr(args,k)) for k in
                                                     ("driver","portal","console","dispatcher")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("driver", "portal", "dispatcher", "console", "project"):
        parser.add_argument("--"+name, type=lambda s: Path(s).resolve(strict=True), required=True)
    parser.add_argument("--sheet", choices=tuple(SHEETS), required=True)
    parser.add_argument("--browser", choices=("chromium","firefox"), required=True)
    parser.add_argument("--out", type=Path)
    options = parser.parse_args()
    report = rehearse(options)
    if options.out:
        with (options.out / "rehearsal.json").open("x", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
    print("Technical rehearsal passed", options.sheet, options.browser)
