"""Check the two Fig5 stimuli, event markers and recovery windows in a fresh browser."""
import argparse
import json
import math
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from browser_fig5 import COURSE_INDEX, check, serve


def measurements(archive):
    """Reconstruct the answer key directly from all nine columns of the served archive."""
    rows = archive["samples"]
    check(archive["kind"] == "archive" and archive["hz"] == 8000 and len(rows) == 3200,
          "Unexpected Fig5 archive")
    check(archive["columns"] == ["t0", "t1", "CSNM.Output[0]", "CSNM.Output[1]", "CSNM.Output[2]",
                                "IaF.Output[0]", "IaF.Output[1]", "IaF.Output[2]", "PGenerator.Output"],
          "Unexpected signal order")
    for i, row in enumerate(rows):
        check(len(row) == 9 and all(math.isfinite(x) for x in row) and
              max(abs(row[j] - (i + j) / 8000) for j in (0, 1)) <= 1e-12, f"Bad row {i}")
        check(row[8] == int(800 <= i < 808 or 2400 <= i < 2408), f"Invalid pulse at {i}")
        for col in (3, 6):
            check((row[col] == 0 and row[col + 1] == -1) or
                  (row[col] == 1 and 0 <= row[col + 1] <= 1 / 8000), f"Bad marker {i}, {col}")
    result = []
    for n, start in enumerate((800, 2400)):
        pulse = dict(start=start, end=start + 7, durationMs=8 / 8, models={})
        for model, column, marker, peak in (("CSNM", 2, 817, 913), ("IaF", 5, 820, 924)):
            spikes = [i for i in range(n * 1600, (n + 1) * 1600) if rows[i][column + 1] == 1]
            maximum = max(range(start + 39, start + 800), key=lambda i: rows[i][column])
            check(spikes == [marker + 1600 * n] and maximum == peak + 1600 * n, f"Unexpected {model} events")
            i = spikes[0]
            pulse["models"][model] = dict(tick=i, t0Ms=1000 * rows[i][0], t1Ms=1000 * rows[i][1],
                                           offsetMs=1000 * rows[i][column + 2],
                                           eventMs=1000 * (rows[i][0] + rows[i][column + 2]),
                                           peakTick=maximum, peakMs=1000 * rows[maximum][1])
        result.append(pulse)
    return result


def check_browser(engine, url, output):
    errors, requests, screenshots, sizes = [], set(), [], []
    skills = ("Pulse", "Event", "Peak", "Claim")
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(headless=True)
        context = browser.new_context(locale="ru-RU", viewport={"width": 1360, "height": 900})

        def local_only(route):
            request = route.request
            if request.method == "GET" and request.url.startswith(url):
                requests.add(urlsplit(request.url).path)
                route.continue_()
            else:
                errors.append(request.url)
                route.abort()

        context.route("**/*", local_only)
        context.on("weberror", lambda event: errors.append(str(event.error)))
        page = context.new_page()
        page.set_default_timeout(6000)
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        find = page.locator

        def press(selector, key="Enter"):
            field = find("#" + selector)
            expect(field).to_be_visible()
            expect(field).to_be_enabled()
            field.focus()
            expect(field).to_be_focused()
            page.keyboard.press(key)

        def seek(tick):
            find("#signalTick").fill(str(tick))
            press("signalTick")
            expect(find("#signalSlider")).to_have_value(str(tick))
            expect(find("#signalIssue")).to_have_text("")

        def check_skills(count):
            for n, name in enumerate(skills):
                expect(find("#skill" + name)).to_have_text("Подтверждено" if n < count else "Ещё не проверено")
            expect(find("#signalCount")).to_have_text(f"{count} из 4")

        def answer(correct, count, field=None):
            press("signalCheck")
            expect(find("#signalFeedback")).to_have_attribute("data-ok", str(correct).lower())
            expect(find("#signalFeedback")).not_to_have_text("")
            if field:
                expect(find("#" + field)).to_have_attribute("aria-invalid", "true")
                expect(find("#" + field)).to_be_focused()
            check_skills(count)

        def screen(stage, width):
            page.set_viewport_size(dict(width=width, height=900))
            page.wait_for_function("() => { const s = document.getElementById('signalPlot'); "
                                   "return s.clientWidth > 0 && s.viewBox.baseVal.width === s.clientWidth; }")
            clipped = page.evaluate("""() => [...document.querySelectorAll(
                '#fig5-signals .panel, #fig5-signals input, #fig5-signals button, #fig5-signals select, ' +
                '#signalPlot text, #signalRaw, #fig5-signals dd, #fig5-signals label'
            )].filter(e => {
                const b=e.getBoundingClientRect();
                return b.width && (b.left < -1 || b.right > innerWidth + 1 ||
                   (e.clientWidth && e.scrollWidth > e.clientWidth+1 && e.tagName !== 'INPUT'));
            }).map(e => e.id || e.tagName)""")
            check(not clipped and page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                  f"Overflow at {width}, {stage}: {clipped}")
            sizes.append(dict(width=width, stage=stage))
            if output:
                file = output / f"{engine}-{stage}-{width}.png"
                page.screenshot(path=str(file), full_page=True)
                screenshots.append(file.name)

        with page.expect_response(url + "archive/Fig5.json") as response:
            page.goto(url)
        archive = response.value.json()
        pulses = measurements(archive)
        expect(find("#loading")).to_be_hidden()
        # Enter from a real accepted answer in the original exercise.
        press("cursor", "Home")
        for target, k in ((913, 0), (924, 1)):
            slider = find("#cursor")
            slider.focus()
            for _ in range(target - int(slider.input_value())):
                page.keyboard.press("ArrowRight")
            find(f"button[data-mark='{k}']").click()
        press("check")
        expect(find("#feedback")).to_have_attribute("data-ok", "true")
        press("openSignals")
        expect(find("#signalLab")).to_be_visible()
        expect(find("nav a[href='#fig5']")).to_have_attribute("aria-current", "page")
        expect(find("#main")).to_be_focused()
        press("signalAbout")
        expect(find("#source")).to_be_visible()
        page.keyboard.press("Escape")
        expect(find("#signalAbout")).to_be_focused()
        check_skills(0)
        expect(find("#signalT1")).to_have_text("100,000 мс")
        expect(find("#signalPulse")).to_have_text("0")
        press("signalSlider", "ArrowRight")
        expect(find("#signalTick")).to_have_value("800")
        expect(find("#signalT0")).to_have_text("100,000 мс")
        expect(find("#signalT1")).to_have_text("100,125 мс")
        expect(find("#signalPulse")).to_have_text("1")
        for invalid in ("-1", "3200", "800.0", "1e2", ""):
            find("#signalTick").fill(invalid)
            press("signalTick")
            expect(find("#signalIssue")).not_to_have_text("")
            expect(find("#signalSlider")).to_have_value("800")
        find("#signalView").select_option("all")
        press("signalSlider", "Home")
        expect(find("#signalBack")).to_be_disabled()
        press("signalSlider", "End")
        expect(find("#signalT1")).to_have_text("400,000 мс")
        expect(find("#signalNext")).to_be_disabled()
        find("#signalView").select_option("first")
        for n, pulse in enumerate(pulses, 1):
            for tick, value in ((pulse["start"] - 1, 0), (pulse["start"], 1), (pulse["end"], 1), (pulse["end"] + 1, 0)):
                seek(tick)
                expect(find("#signalPulse")).to_have_text(str(value))
            find(f"#pulseStart{n:02}").fill(str(pulse["start"] // 8))
            find(f"#pulseLength{n:02}").fill("1,0" if n == 1 else "1.000")
        for wrong in ("", "0,875", "1 мс", "1e0", "1.0,0", "Infinity", "0x1", "NaN"):
            find("#pulseLength02").fill(wrong)
            answer(False, 0, "pulseLength02")
        find("#pulseLength02").fill("1.000")
        find("#pulseStart01").fill("100,125")
        answer(False, 0, "pulseStart01")
        find("#pulseStart01").fill("100,000")
        answer(True, 1)
        press("signalContinue")
        expect(find("#signalTask")).to_be_focused()
        expect(find("#eventStudy")).to_be_visible()
        find("#signalRecord summary").click()
        for n, pulse in enumerate(pulses, 1):
            for model, item in pulse["models"].items():
                prefix, suffix = "#" + model.lower(), f"{model}{n:02}"
                seek(item["tick"])
                expect(find(prefix + "Marker")).to_have_text("1")
                expect(find(prefix + "Offset")).to_have_text(f"{item['offsetMs']:.9f} мс".replace(".", ","))
                for pos in (0, 1):
                    expect(find(f"#signalT{pos}")).to_have_text(f"{item[f't{pos}Ms']:.3f} мс".replace(".", ","))
                raw = find("#signalRaw").text_content().splitlines()
                check([line.split(" = ")[0] for line in raw] == archive["columns"] and
                      [float(line.split(" = ")[1]) for line in raw] == archive["samples"][item["tick"]],
                      "Raw fields are rounded or out of order")
                find("#eventTick" + suffix).fill(str(item["tick"]))
                # Substituting t1 for t0 preserves the difference but must fail.
                find("#eventTime" + suffix).fill(f"{item['eventMs'] + .125:.6f}")
        answer(False, 1, "eventTimeCSNM01")
        for n, pulse in enumerate(pulses, 1):
            for model, item in pulse["models"].items():
                value = f"{item['eventMs']:.6f}"
                find(f"#eventTime{model}{n:02}").fill(value.replace(".", ",") if n == 1 else value)
        find("#eventTickIaF02").fill("820")
        answer(False, 1, "eventTickIaF02")
        find("#eventTickIaF02").fill("2420")
        seek(817)
        answer(True, 2)
        expect(find("#signalFeedback")).to_contain_text("0,341876")
        expect(find("#signalFeedback")).to_contain_text("0,341834")
        for width in (320, 390, 1360):
            screen("events", width)
        press("signalContinue")
        for n, pulse in enumerate(pulses, 1):
            for model, item in pulse["models"].items():
                seek(item["peakTick"])
                expect(find("#" + model.lower() + "Marker")).to_have_text("0")
                expect(find("#" + model.lower() + "Offset")).to_have_text("нет")
                expect(find("#signalT1")).to_have_text(f"{item['peakMs']:.3f} мс".replace(".", ","))
                find(f"#peakTime{model}{n:02}").fill(f"{item['peakMs'] - .125:.3f}")
        answer(False, 2, "peakTimeCSNM01")
        for n, pulse in enumerate(pulses, 1):
            for model, item in pulse["models"].items():
                value = f"{item['peakMs']:.3f}"
                find(f"#peakTime{model}{n:02}").fill(value if n == 1 else value.replace(".", ","))
        find("#peakTimeIaF02").fill("302,522260")
        answer(False, 2, "peakTimeIaF02")
        find("#peakTimeIaF02").fill("315,625")
        answer(True, 3)
        expect(find("#signalFeedback")).to_contain_text("В обоих интервалах максимум IaF наступил на 1,375 мс позже максимума CSNM.")
        screen("peaks", 320)
        press("signalContinue")
        for option in ("highest", "input", "marker"):
            find(f"#claimStudy input[value='{option}']").check()
            answer(option == "marker", 4 if option == "marker" else 3)
        screen("claim", 1360)
        press("signalsCourse")
        expect(find("#courseIndex")).to_be_visible()
        expect(find("#skillMeasure")).to_have_text("Подтверждено")
        expect(find("#skillInterpret")).to_have_text("Ещё не проверено")
        page.reload()
        expect(find("#signalLoading")).to_be_hidden()
        expect(find("#skillClaim")).to_have_text("Подтверждено")
        check_skills(4)
        find("#signalPractice summary").click()
        expect(find("#signalPractice details")).to_contain_text("Совпадения кривых недостаточно")
        expect(find("#courseControl")).to_have_attribute("href", "#control")
        press("courseSignals")
        find("#signalTask").select_option("event")
        expect(find("#eventTickIaF02")).to_have_value("2420")
        find("#fig5-signals a[href='#fig5']").first.click()
        expect(find("#count")).to_have_text("2 из 2")
        expect(find("#feedback")).to_have_attribute("data-ok", "true")
        press("goCourse")
        press("reset")
        press("cancel")
        check_skills(4)
        page.evaluate("localStorage.setItem('test.unrelated', 'keep')")
        press("reset")
        press("forget")
        check_skills(0)
        page.reload()
        expect(find("#skillMeasure")).to_have_text("Ещё не проверено")
        press("courseSignals")
        expect(find("#signalLab")).to_be_visible()
        check_skills(0)
        expect(find("#pulseStart01")).to_have_value("")
        check(page.evaluate("Object.keys(localStorage).length===1 && localStorage.getItem('test.unrelated')==='keep'"),
              "Lesson cleanup changed unrelated data or left results behind")

        # Only alter responses in this disposable tab. Invalid pairs cannot earn credit.
        for tick, col, bad in ((817, 4, -1), (818, 4, 0), (820, 6, 2), (2407, 8, 0)):
            other = context.new_page()
            broken = dict(archive, samples=archive["samples"].copy())
            broken["samples"][tick] = archive["samples"][tick].copy()
            broken["samples"][tick][col] = bad
            other.route(url + "archive/Fig5.json", lambda route: route.fulfill(json=broken))
            other.goto(url + "#fig5-signals")
            expect(other.locator("#signalLoading")).to_contain_text("Не удалось проверить")
            expect(other.locator("#signalLab")).to_be_hidden()
            other.close()
        browser.close()
    check(not errors, str(errors))
    check(requests == COURSE_INDEX | {"/", "/portal.js", "/portal.css", "/guide.css", "/plot.js", "/archive/Fig5.json"},
          f"Unexpected requests {requests}")
    return dict(status="passed", browser=engine, pulses=pulses, skills=list(skills), viewports=sizes,
                requests=sorted(requests), screenshots=screenshots)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"), default="chromium")
    parser.add_argument("--out", type=Path, help="new directory for optional screenshots and report")
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    with serve(args.exe.resolve()) as url:
        result = check_browser(args.browser, url, args.out)
    text = json.dumps(result, indent=2)
    if args.out:
        (args.out / "fig5-signals.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
