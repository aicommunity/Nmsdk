"""Exercise a native Qt editor and a portal client on the same live Fig5 channel."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import tempfile

from designer_integration import Designer, edit, project_files, valid_uuid, verify_state
from desktop_integration import environment, fig5, launch
from dispatch_integration import Session, require, sha, stop, until


def step(folder, driver, signal, acknowledgement):
    log = folder / "live.txt"

    def ready():
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.exists() else []
        require(driver.poll() is None and not any(line.startswith("FAIL") for line in lines),
                f"Qt driver failed at {signal} (exit {driver.returncode}): {lines[-4:]}")
        return (folder / acknowledgement).is_file() and (
            acknowledgement != "03-verified" or lines[-1:] == ["OK PASS"])

    require(not (folder / acknowledgement).exists(), f"Premature Qt acknowledgement {acknowledgement}")
    (folder / signal).touch(exist_ok=False)
    try:
        until(ready, 25)
    except TimeoutError as error:
        raise TimeoutError(f"Qt driver did not acknowledge {signal} with {acknowledgement}") from error


def http_edit(api, steps, initial):
    key = initial["id"]
    driver = api.known[key][0]
    draft = edit(initial, 0.375)
    step(steps, driver, "01-input", "01-editing")
    api.conflict({"action": "inspect", "id": key}, "editor_busy")
    api.conflict(edit(initial, 0.375), "editor_busy")
    step(steps, driver, "02-commit", "02-changed")
    api.conflict(draft, "revision_conflict")
    current = api.inspect(key)
    verify_state(current, 0.625, True, initial)
    message = edit(current, draft["value"])
    final = api.accepted(current, message, api.post(message))
    step(steps, driver, "03-read", "03-verified")
    return final


def observe(browser, api, steps, initial):
    from playwright.sync_api import expect

    page, url = browser.page, api.session.url
    key = initial["id"]
    driver = api.known[key][0]
    panel = page.locator("#designerPanel")
    field, apply = panel.locator("#designerValue"), panel.locator("#designerApply")
    refresh = panel.locator("#designerRefresh")
    inspect = {"action": "inspect", "id": key}
    edits, refusals = [], []
    allowed_edit = None

    def route(handler):
        request = handler.request
        if request.method == "GET" and request.url.startswith(url):
            return handler.continue_()
        if request.method == "POST" and request.url == url + "api/designer":
            body = request.post_data_json
            if body == inspect:
                return handler.continue_()
            token = body.get("command")
            if not edits and allowed_edit and valid_uuid(token) and body == dict(allowed_edit, command=token):
                edits.append(body)
                return handler.continue_()
        browser.failures.append(f"Unexpected {request.method} {request.url} {request.post_data}")
        handler.abort()

    def response(reply):
        if reply.status == 409 and reply.url == url + "api/designer" and reply.request.post_data_json == inspect:
            refusals.append(reply)
        elif not reply.ok:
            browser.failures.append(f"HTTP {reply.status} {reply.url}")

    def displayed(state):
        row = state["channels"][0]
        for name, value in (("instance-id", key), ("pid", state["pid"]), ("project", state["project"]),
                            ("revision", state["revision"]), ("channel", row["channel"]),
                            ("dirty", str(state["dirty"]).lower())):
            expect(panel).to_have_attribute("data-" + name, value)
        expect(panel.locator("#designerChannel")).to_have_value(row["channel"])
        expect(panel.locator("#designerCurrent")).to_have_attribute("data-value", f'{row["amplitude"]:g}')

    def capture(number):
        if browser.out:
            page.screenshot(path=str(browser.out / f"{number}-browser.png"), full_page=True)
        require(not browser.failures, str(browser.failures))

    page.route("**/*", route)
    page.on("response", response)
    page.on("requestfailed", lambda req: browser.failures.append(f"{req.failure} {req.url}"))
    page.goto(url + "#control")
    page.locator(f'#instances > li[data-instance-id="{key}"] button[data-action="inspect"]').click()
    expect(panel).to_have_attribute("data-state", "ready", timeout=12000)
    displayed(initial)
    field.fill("0,375")
    expect(panel).to_have_attribute("data-state", "editing")
    expect(apply).to_be_enabled()

    step(steps, driver, "01-input", "01-editing")
    # A direct write must fail even before the next browser poll blocks the button.
    api.conflict(edit(initial, 0.375), "editor_busy")
    expect(panel.locator("#designerNote")).to_contain_text("Завершите ввод", timeout=12000)
    expect(field).to_have_value("0,375")
    expect(apply).to_be_disabled()
    displayed(initial)
    capture("01")

    step(steps, driver, "02-commit", "02-changed")
    expect(panel).to_have_attribute("data-state", "conflict", timeout=12000)
    current = api.inspect(key)
    verify_state(current, 0.625, True, initial)
    displayed(current)
    expect(field).to_have_value("0,375")
    expect(apply).to_be_disabled()
    capture("02")

    refresh.click()
    expect(apply).to_be_enabled()
    expect(field).to_have_value("0,375")
    displayed(current)
    require(not edits and api.inspect(key) == current, "Refresh submitted the browser draft")
    allowed_edit = edit(current, 0.375)
    with page.expect_response(lambda r: r.url == url + "api/designer"
                              and r.request.post_data_json.get("action") == "edit") as receipt:
        apply.click()
    expect(panel).to_have_attribute("data-state", "applied", timeout=12000)
    require(len(edits) == 1 and receipt.value.status == 200, "Missing browser edit acknowledgement")
    final = api.accepted(current, edits[0], receipt.value.json())
    displayed(final)
    expect(field).to_have_value("")
    step(steps, driver, "03-read", "03-verified")
    capture("03")
    busy = {"ok": False, "version": 1, "id": key, "pid": initial["pid"], "error": "editor_busy"}
    require(refusals and all(reply.json() == busy for reply in refusals), "Unexpected inspection refusal")
    expect(page.locator("#runs > li")).to_have_count(0)
    require(not browser.failures, str(browser.failures))
    return final


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "dispatcher", "console", "gui", "driver", "project"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    project = args.project.resolve(strict=True)
    gui, driver = args.gui.resolve(strict=True), args.driver.resolve(strict=True)
    require(not driver.samefile(gui), "Use a separate GuiLayoutAudit executable")
    files = fig5(project)
    with tempfile.TemporaryDirectory(prefix="nm-live-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances = base / "instances"
        instances.mkdir(mode=0o700)
        (base / "ipc").mkdir(mode=0o700)
        session = Session(base, args.portal.resolve(strict=True), args.dispatcher.resolve(strict=True),
                          args.console.resolve(strict=True), project)
        session.env = environment(base, instances)
        stack.callback(session.close)
        known = {}
        first = launch(stack, driver, instances, files, known, live=True)
        second = launch(stack, gui, instances, files, known)
        require(known[first][0].pid != known[second][0].pid, "Expected independent desktops")
        steps = base / "desktop-01" / "steps"
        require((steps / "fixture.flag").is_file(), "Missing private Qt test fixture")
        session.start_manager()
        session.start_web()
        api = Designer(session, known)
        api.online()
        initial, other = api.inspect(first), api.inspect(second)
        for state in (initial, other):
            verify_state(state, 1, False)
        require(initial["project"] != other["project"]
                and initial["channels"][0]["channel"] != other["channels"][0]["channel"],
                "Two copies of Fig5 share an address")
        before = project_files(base, files)
        if args.browser:
            from browser_instances import BrowserObserver
            with ExitStack() as ui:
                browser = BrowserObserver(ui, args.browser, args.out)
                final = observe(browser, api, steps, initial)
        else:
            if args.out:
                args.out.mkdir(parents=True, exist_ok=False)
            final = http_edit(api, steps, initial)
        if args.out:
            shutil.copyfile(steps / "live.txt", args.out / "live.txt")
            for number in ("01", "02", "03"):
                source = steps / f"{number}.png"
                require(source.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"), f"Invalid Qt screenshot {number}")
                shutil.copyfile(source, args.out / f"{number}-qt.png")
            require(sha(args.out / "02-qt.png") != sha(args.out / "03-qt.png"),
                    "The native captures do not distinguish the two committed values. Check the Qt fonts.")
        api.online()
        require(api.inspect(first) == final and api.inspect(second) == other, "Unexpected desktop change")
        require(project_files(base, files) == before, "Editing silently saved a project")
        stop(session.manager)
        session.api(status=503)
        session.start_manager()
        api.online()
        require(api.inspect(first) == final and api.inspect(second) == other, "Restart lost desktop state")
        require(project_files(base, files) == before, "Restart changed a designer project")
        require({p.name: sha(p) for p in session.project.iterdir()} == session.before,
                "Dispatcher project changed")
    require(fig5(project) == files, "Original project changed")
    checks = ["independent designers", "native editor busy", "native commit visible", "revision conflict",
              "explicit refresh", "portal edit acknowledged", "native cell verified", "dispatcher restart",
              "second designer unchanged", "no silent save", "unchanged originals", "empty queue"]
    if args.browser:
        checks += ["browser draft retained", "no unexpected browser errors"]
    print(json.dumps({"status": "passed", "browser": args.browser, "instances": len(known),
                      "gui_sha256": sha(gui), "driver_sha256": sha(driver), "checks": checks}, indent=2))


if __name__ == "__main__":
    main()
