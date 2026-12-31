"""Exercise the local portal in a disposable browser profile. Requires developer Playwright."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


COURSE_INDEX = {"/course.js", "/course-model.js", "/course-proof.js", "/course.json", "/course.css"}


@contextmanager
def serve(exe):
    with subprocess.Popen([str(exe), "--port", "0"], stdout=subprocess.PIPE, text=True) as server:
        try:
            url = server.stdout.readline().strip()
            parsed = urlsplit(url)
            if parsed.hostname != "127.0.0.1" or not parsed.port or parsed.scheme != "http":
                raise RuntimeError("The portal did not start locally")
            yield url
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def check_browser(engine, url, output=None):
    errors, requests, screenshots = [], set(), []
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(headless=True)
        context = browser.new_context(locale="ru-RU", viewport={"width": 1360, "height": 900})

        def local_only(route):
            link = route.request.url
            if link.startswith(url):
                requests.add(urlsplit(link).path)
                route.continue_()
            else:
                errors.append(link)
                route.abort()

        context.route("**/*", local_only)
        page = context.new_page()
        page.set_default_timeout(6000)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        find = page.locator

        def key(selector, action="Enter"):
            expect(find(selector)).to_be_visible()
            expect(find(selector)).to_be_enabled()
            find(selector).focus()
            expect(find(selector)).to_be_focused()
            page.keyboard.press(action)

        def seek(offset):
            expect(find("#cursor")).to_be_visible()
            find("#cursor").focus()
            page.keyboard.press("Home")
            for _ in range(offset):
                page.keyboard.press("ArrowRight")

        def shot(name):
            if output:
                path = output / f"{engine}-{name}.png"
                page.screenshot(path=str(path), full_page=True)
                screenshots.append(path.name)

        page.goto(url)
        expect(find("#loading")).to_be_hidden()
        expect(find("#plot .signal")).to_have_count(2)
        expect(find("#moment")).to_have_text("112,000 мс")
        expect(find("#check")).to_be_disabled()
        expect(find("#warning")).to_be_hidden()
        shot("start")
        key("#about")
        expect(find("#source")).to_be_visible()
        expect(find("#source a")).to_have_count(2)
        page.keyboard.press("Escape")
        expect(find("#about")).to_be_focused()

        # The whole trace contains larger peaks outside the requested window.
        key("[data-zoom=all]")
        key("#cursor", "End")
        expect(find("#moment")).to_have_text("400,000 мс")
        key("[data-mark='0']")
        expect(find("#feedback")).to_contain_text("вне интервала")
        expect(find("#count")).to_have_text("0 из 2")
        key("[data-zoom=window]")
        key("#cursor", "Home")
        expect(find("#moment")).to_have_text("105,000 мс")
        key("#cursor", "End")
        expect(find("#moment")).to_have_text("200,000 мс")
        key("[data-zoom=detail]")
        key("#tips")
        expect(find("#tip")).to_be_visible()
        key("#tips")
        # A common one-tick offset preserves the difference but must not pass.
        for k, offset in enumerate((49, 60)):
            seek(offset)
            key(f"[data-mark='{k}']")
        expect(find("#delay")).to_have_text("1,375 мс")
        key("#check")
        expect(find("#feedback")).to_have_attribute("data-ok", "false")
        expect(find("#feedback")).to_contain_text("CSNM — сдвиньте отметку на один такт правее.")
        expect(find("#feedback")).to_contain_text("IaF — сдвиньте отметку на один такт правее.")
        # A late course response must not steal an archive link's keyboard focus.
        waiting = []
        def hold(route):
            waiting.append(route)
        page.route("**/course.json", hold, times=1)
        with page.expect_request("**/course.json"):
            key("#goCourse")
        expect(find("#skillMeasure")).to_have_text("Ещё не проверено")
        archive = find("#courseArchive a[href='#fig5']")
        archive.focus()
        expect(archive).to_be_focused()
        check(len(waiting) == 1, "The page must request course data exactly once")
        waiting.pop().continue_()
        expect(find("#courseIndex")).to_be_visible()
        expect(archive).to_be_focused()
        page.keyboard.press("Enter")
        expect(find("#count")).to_have_text("2 из 2")
        for k, (offset, t) in enumerate(((50, "114,250 мс"), (61, "115,625 мс"))):
            seek(offset)
            expect(find("#moment")).to_have_text(t)
            key(f"[data-mark='{k}']")
        expect(find("[data-mark='0'] strong")).to_have_text("114,250 мс")
        expect(find("[data-mark='1'] strong")).to_have_text("115,625 мс")
        key("#check")
        expect(find("#feedback")).to_have_attribute("data-ok", "true")
        expect(find("#feedback")).to_contain_text("1,375 мс")
        page.reload()
        expect(find("#count")).to_have_text("2 из 2")
        expect(find("#feedback")).to_have_attribute("data-ok", "true")
        shot("measured")
        key("#goCourse")
        expect(find("#skillMeasure")).to_have_text("Подтверждено")
        expect(find("#skillInterpret")).to_have_text("Ещё не проверено")
        key("#course a[href='#fig5']")
        for option in ("all", "spike", "record"):
            find(f"input[value={option}]").check()
            find("#question button").click()
            expect(find("#answer")).to_have_attribute("data-ok", str(option == "record").lower())
        # Exercise pointer selection and check that marks and credit are separate.
        # The interpretation question can leave the chart above the viewport.
        # Click a visible axis label and check the exact end-of-tick sample.
        find("#plot").scroll_into_view_if_needed()
        find("#plot").get_by_text("117", exact=True).click()
        expect(find("#moment")).to_have_text("117,000 мс")
        expect(find("#cursor")).to_have_value("935")
        key("#clear")
        expect(find("#count")).to_have_text("0 из 2")
        for section in ("control", "help", "course"):
            key(f"nav a[href='#{section}']")
            expect(find("#" + section)).to_be_visible()
            if section == "help":
                expect(find("#guideContents")).to_be_visible()
        page.reload()
        expect(find("#skillMeasure")).to_have_text("Подтверждено")
        expect(find("#skillInterpret")).to_have_text("Подтверждено")
        key("#reset")
        key("#cancel")
        expect(find("#skillInterpret")).to_have_text("Подтверждено")
        key("#reset")
        key("#forget")
        page.reload()
        expect(find("#skillMeasure")).to_have_text("Ещё не проверено")
        expect(find("#skillInterpret")).to_have_text("Ещё не проверено")
        key("#course a[href='#fig5']")
        expect(find("#plot .signal")).to_have_count(2)
        sizes = [(320, 680), (390, 844), (768, 1024), (940, 760), (1280, 720), (1920, 1080)]
        for width, height in sizes:
            page.set_viewport_size(dict(width=width, height=height))
            page.wait_for_function(
                "() => {const e=document.getElementById('plot'); return e.viewBox.baseVal.width===e.clientWidth}")
            check(page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                  f"Horizontal overflow at {width}")
            check(page.evaluate("""() => [...document.querySelectorAll('#drawing text')].every(e=>{
                const b=e.getBoundingClientRect();
                return b.left >= 0 && b.right <= innerWidth
            })"""), f"Clipped plot label at {width}")
            if width in (390, 1280):
                shot(str(width))
        # A new profile must start with no credit even after a successful exercise.
        key("input[value=record]", "Space")
        key("#question button")
        expect(find("#answer")).to_have_attribute("data-ok", "true")
        isolated = browser.new_context(locale="ru-RU")
        isolated.route("**/*", local_only)
        other = isolated.new_page()
        other.goto(url + "#course")
        expect(other.locator("#courseIndex")).to_be_visible()
        expect(other.locator("#skillInterpret")).to_have_text("Ещё не проверено")
        isolated.close()
        browser.close()
    check(not errors, str(errors))
    check(requests == COURSE_INDEX | {"/", "/portal.js", "/portal.css", "/guide.css", "/guide.js", "/guide.json", "/plot.js", "/archive/Fig5.json"},
          f"Unexpected request list {requests}")
    return {"browser": engine, "viewports": sizes, "requests": sorted(requests), "screenshots": screenshots}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"), default="chromium")
    parser.add_argument("--out", type=Path, help="new directory for optional screenshots")
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    with serve(args.exe.resolve()) as url:
        result = check_browser(args.browser, url, args.out)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
