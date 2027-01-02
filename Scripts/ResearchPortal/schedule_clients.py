"""Exercise the same paused Fig5 worker from the real Qt window and the portal."""
import shutil

from dispatch_integration import command, read, require, sha, submit
from live_designer import step
from schedule_delivery import TRACE, counters, paused, stimulate
import worker_interactive as worker


def add(browser, key, tick, amplitude, count):
    row = browser._row(key)
    expect = browser.expect
    expect(row).to_have_attribute("data-mode", "interactive")
    expect(row).to_have_attribute("data-confirmed", str(count - 1), timeout=15000)
    form = row.locator(".stimulusForm")
    field = form.locator(".stimulusTick")
    level = form.locator(".stimulusAmplitude")
    button = form.locator('[data-action="stimulate"]')
    field.fill("3200")
    level.fill("0,25")
    expect(button).to_be_disabled()
    field.fill(str(tick))
    level.fill("1.125")
    expect(button).to_be_disabled()
    level.fill(str(amplitude).replace(".", ","))
    expect(button).to_be_enabled()
    _, reply = browser._click(button, stimulate(key, tick, amplitude))
    require(reply["id"] == key, "The browser addressed a different run")
    expect(row).to_have_attribute("data-confirmed", str(count), timeout=15000)
    expect(row).to_have_attribute("data-applied", "0")


def inspect(browser, key, result):
    row = browser._row(key)
    expect = browser.expect
    expect(row).to_have_attribute("data-state", "completed", timeout=20000)
    expect(row).to_have_attribute("data-applied", "4")
    button = row.locator('[data-action="result"]')
    url = browser.session.url + f"api/runs/{key}/result"
    panel = browser.page.locator("#runResult")
    # Omitting the last assignment cannot be detected from the trace alone.
    browser.incomplete = (url, dict(result, changes=result["changes"][:-1]))
    button.click()
    expect(browser.page.locator("#resultNote")).to_contain_text("Данные не прошли сверку")
    expect(panel).to_be_hidden()
    browser.check()
    with browser.page.expect_response(url):
        button.click()
    expect(panel).to_have_attribute("data-mode", "interactive")
    expect(panel).to_be_visible()
    expect(browser.page.locator("#runJournal")).to_be_visible()
    rows = browser.page.locator("#runChanges > li")
    expect(rows).to_have_count(4)
    for i, event in enumerate(result["changes"]):
        for name, field in [("actor", "actor"), ("tick", "completedTicks"), ("order", "order"),
                            ("command-id", "commandId"), ("previous", "previous"), ("accepted", "accepted")]:
            expect(rows.nth(i)).to_have_attribute("data-" + name, str(event[field]))
    rows.nth(3).locator("button").click()
    expect(browser.page.locator("#runCursor")).to_have_value("802")
    browser._capture("schedule")


def exercise(api, steps, driver, browser, original, other, out):
    session = api.session
    (steps / "schedule.flag").touch(exist_ok=False)
    step(steps, driver, "queue.flag", "12-first")
    key = read(steps / "12.json")["acceptedId"]
    paused(session, key, 1)
    first = session.find(key)
    require(first.get("initiatedBy") == "window" and first["source"]["id"] == original["id"] and
            first["source"]["revision"] == original["revision"] and first["source"]["amplitude"] == 1,
            "The interactive run did not capture the selected project")
    if browser:
        browser.observe(key, first["source"])
    for count, (tick, amplitude) in enumerate(((800, .75), (801, .5)), 2):
        if browser:
            add(browser, key, tick, amplitude, count)
        else:
            session.api(stimulate(key, tick, amplitude))
        paused(session, key, count)
    step(steps, driver, "13-browser", "13-fourth")
    paused(session, key, 4)
    if browser:
        browser.expect(browser._row(key)).to_have_attribute("data-confirmed", "4", timeout=15000)
        browser.resume(key)
    else:
        session.api(command("resume", id=key))
    step(steps, driver, "14-start", "14-observed")
    require(counters(session.wait(key, "completed")) == (4, 4, 4), "Wrong final counts")
    result = session.api(suffix=f"/{key}/result")
    require(result["mode"] == "interactive" and result["matchesArchive"] is False and
            result["initiatedBy"] == "window" and result["source"] == first["source"], "Invalid result origin")
    folder = session.run_dir(key)
    request = read(folder / "request.json")
    channel = request["channels"][0]["channelId"]
    plan, changes = worker.events(key)
    for i, actor in enumerate(("window", "browser", "browser", "window"), 1):
        for items in (plan, changes):
            items[i-1].update(actor=actor, commandId=str(i), channelId=channel)
    worker.same("cross-client journal", changes, result["changes"])
    identity = dict(version=1, runId=key, channelId=channel, instanceId=request["run"]["instanceId"])
    report = {}
    worker.verify(folder, identity, request, "completed", plan, changes, report)
    require(report["traceSha256"] == TRACE, "Cross-client trace differs from standalone worker")
    second = dict(submit(True), mode="interactive")
    if browser:
        inspect(browser, key, result)
        browser.page.locator("#startInteractive").check()
        browser.expect(browser.page.locator("#startPaused")).to_be_disabled()
        browser.expect(browser.page.locator("#startPaused")).to_be_checked()
        _, reply = browser._click(browser.page.locator("#submitRun"), second)
    else:
        reply = session.api(second)
    target = reply["id"]
    paused(session, target, 0)
    (steps / "15.id").write_text(target, encoding="ascii")
    step(steps, driver, "15-stop", "15-cancelled")
    require(session.wait(target, "cancelled")["ticks"] == 0 and
            session.find(key)["state"] == "completed", "Incorrect cancellation")
    require(api.inspect(original["id"]) == original and api.inspect(other["id"]) == other,
            "A scheduled change modified an open project")
    history = read(session.home / "queue.json")["commands"]
    require(len(history) == 8 and
            sum(e.get("initiatedBy") == "window" for e in history.values()) == 4, "Unexpected command origins")
    if browser:
        browser.check()
    for i in range(11, 16):
        require((steps / f"{i}.png").stat().st_size > 1000, "Missing Qt capture")
        if out:
            for suffix in ("png", "json"):
                shutil.copyfile(steps / f"{i}.{suffix}", out / f"qt-{i}.{suffix}")
    if out:
        shutil.copyfile(steps / "live.txt", out / "live.txt")
    return dict(report, commands=len(history), runs=2, cancelled_ticks=0)
