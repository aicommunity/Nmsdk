"""Accept two fresh, manually pasted Fig5 receipts in the offline course, using a real console."""
import argparse
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from browser_fig5 import serve
from course_console import Trial
from desktop_integration import DesktopTemp
from dispatch_integration import require, sha
from worker_interactive import compact, same, sha as digest


def exercise(page, url, trial, out=None):
    skill = page.locator('#coursePractice [data-skill="console"]')
    locate = lambda suffix: page.locator("#courseConsole" + suffix)
    issue = locate("Issue")
    key = "NeuroModeler.course.v1"

    def marks():
        return page.evaluate("k => JSON.parse(localStorage.getItem(k))?.evidence ?? []", key)

    def verify(check, run, error=""):
        locate("Check").fill(check)
        locate("Run").fill(run)
        locate("Accept").press("Enter")
        if error:
            expect(skill.locator('[role="status"]')).to_contain_text(error)
            expect(skill).to_have_attribute("data-status", "pending")
            same("no false confirmation", [], marks())

    def begin():
        issue.press("Enter")
        expect(locate("Win")).to_be_focused()
        token, = re.findall(r"'([a-f0-9]{32})'", locate("Win").input_value())
        same("PowerShell", f"$env:NMSDK_COURSE_REQUEST='{token}'", locate("Win").input_value())
        same("Linux", f"export NMSDK_COURSE_REQUEST='{token}'", locate("Linux").input_value())
        expect(skill).to_contain_text(r"Remove-Item Env:\NMSDK_COURSE_REQUEST")
        expect(skill).to_contain_text("unset NMSDK_COURSE_REQUEST")
        return token

    page.goto(url + "#course/08")
    expect(skill).to_have_attribute("data-status", "pending")
    old, code = begin(), begin()
    require(old != code, "Repeated request")
    require(page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
                [...document.querySelectorAll('#coursePractice textarea')].every(e =>
                e.getBoundingClientRect().right <= innerWidth+1 && e.scrollWidth <= e.clientWidth+1)"""),
            "Console form does not fit the screen")
    other = trial.run("--check-config", trial.copy("Different 02"), code=code, marker="NM08-C1.")
    result = trial.direct(code)
    check, run = result["check"], result["run"]
    verify(check, "", "полностью")
    verify(run, check, "полностью")
    verify(other, run, "не согласуются")
    verify(check, run[:-1] + ("1" if run[-1] == "0" else "0"), "не согласуются")
    verify(check, run.replace(run.split(".")[1], "1000000000000", 1), "порядок")
    verify(check, run)
    expect(skill).to_have_attribute("data-status", "verified")
    expect(skill.locator(".cr-good")).to_be_focused()
    expect(page.locator("#coursePractice [data-status=verified]")).to_have_count(1)
    a, b = check.split("."), run.split(".")
    run_key = digest(compact(["course-console/1", a[2], b[3], int(b[1]), int(b[2])]))
    proof_key = digest(compact(["course-practice/1", "08", "direct", run_key, a[3], b[4]]))
    record = dict(topic="08", skill="console", action="direct", interface="console",
                  runKey=run_key, proofKey=proof_key, completedAt=int(b[2]))
    same("exact confirmation", [record], marks())
    history = page.evaluate("() => JSON.stringify(localStorage)")
    require(all(v not in history for v in (code, a[2], b[3], str(result["ini"]), "NM08-C1", "NM08-R1")),
            "Course retained a path, request or raw receipt")
    if out:
        skill.screenshot(path=str(out / "confirmed.png"))
    page.reload()
    expect(skill).to_have_attribute("data-status", "verified")
    same("restored confirmation", [record], marks())
    page.locator('#courseBody aside a[href="#course"]').click()
    page.locator("#courseReset").click()
    page.locator("#courseForget").click()
    page.goto(url + "#course/08")
    require(begin() != code, "Old request survived clear")
    verify(check, run, "порядок")
    return dict(proof=record, files=result["files"], rejected=["incomplete", "swapped", "other copy",
                "altered", "order", "after clear"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "console", "project", "archive"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"), required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    args.console = args.console.resolve(strict=True)
    if args.out:
        require(args.project.resolve() not in args.out.resolve().parents, "Keep output outside Fig5")
        args.out.mkdir(parents=True, exist_ok=False)
    with DesktopTemp(prefix="nm-course-") as root, serve(args.portal.resolve()) as url, sync_playwright() as pw:
        browser = getattr(pw, args.browser).launch(headless=True)
        try:
            page = browser.new_page(locale="ru-RU", viewport={"width": 320, "height": 800})
            errors = []

            def allow(route):
                req = route.request
                parsed = urlsplit(req.url)
                if (req.method == "GET" and req.url.startswith(url) and not parsed.query and
                        not parsed.path.startswith("/api/")):
                    return route.continue_()
                errors.append("Unexpected request")
                return route.abort()

            page.route("**/*", allow)
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            result = exercise(page, url, Trial(Path(root).resolve(), args), args.out)
            require(not errors, str(errors))
        finally:
            browser.close()
    text = json.dumps(dict(status="passed", browser=args.browser, console=sha(args.console),
                           portal=sha(args.portal), **result), indent=2)
    if args.out:
        (args.out / "course-console.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
