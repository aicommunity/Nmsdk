"""Verify the standalone Iris2022 lesson against the archived individual responses."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from browser_fig5 import COURSE_INDEX, check, serve


TABLE = [28, 20, 13, 12, 12, 8, 10, 18, 26, 37, 43, 49, 50, 43]
CANONICAL = "79d93a191938afe9701306d75a9bb81fcd8c520249f149037dd83c675d310b31"
ARCHIVE = "/archive/Iris2022.json"
KEY = "NeuroModeler.lesson.iris2022.v1"


def verify_reference(data):
    check(data["kind"] == "archive" and data["version"] == 1 and data["initial"] == 51 and data["additional"] == 61,
          "Unexpected training pair or record format")
    rows = data["authorRecords"]
    check(data["publishedErrors"] == TABLE and len(rows) == 14, "Published totals differ from Table 1")
    canonical = "".join("|".join(",".join(map(str, row[k])) for k in ("D", "S")) + "|" + row["bits"] + "\n"
                        for row in rows)
    check(sha256(canonical.encode("ascii")).hexdigest() == CANONICAL, "Different supplementary data")
    return rows


def inspect_objects(find, previous, n, left, bits):
    for start in (1, 51, 101):
        find("#irisRange").select_option(str(start))
        seen = find("#irisObjects button").evaluate_all("""buttons => buttons.map(b => [
            Number(b.firstElementChild.textContent), b.lastElementChild.textContent, b.dataset.changed==='true'
        ])""")
        for number, (i, pair, changed) in enumerate(seen, start):
            a, b = left[number-1], bits[number-1]
            check(i == number and pair == f"{a}→{b}" and changed == (a != b),
                  f"Stages {previous} to {n}, object {number}: {pair}")
        check(len(seen) == 50, f"Missing responses at stage {n} in group {start}")


def inspect_transitions(page, rows):
    """Compare adjacent stages, including changes hidden by equal error totals."""
    find = page.locator
    transitions = []
    for n, (left, right) in enumerate(zip(rows, rows[1:]), 1):
        a, b = left["bits"], right["bits"]
        find("#irisBefore").select_option(str(n))
        find("#irisAfter").select_option(str(n+1))
        inspect_objects(find, n, n+1, a, b)
        changed = [i for i in range(1, 151) if a[i-1] != b[i-1]]
        fixed = [i for i in changed if int(b[i-1]) == int(51 <= i <= 100)]
        new = [i for i in changed if i not in fixed]
        check(TABLE[n-1] + len(new) - len(fixed) == TABLE[n], f"Wrong error balance at {n}")
        text = f"Изменилось ответов — {len(changed)} из 150."
        if 0 < len(changed) <= 10:
            text += " Объекты № " + ", ".join(map(str, changed)) + "."
        expect(find("#irisChanges")).to_have_text(text)
        if n == 5:
            find("#irisRange").select_option("51")
            find("#irisObjects [value='61']").click()
            expect(find("#irisObject")).to_contain_text("Этап 5 — 0 (пропуск). Этап 6 — 1 (верно).")
        transitions.append(dict(before=n, after=n+1, fixed=fixed, new=new))
    find("#irisBefore").select_option("1")
    return transitions


def inspect_stages(page, rows):
    find = page.locator
    find("#irisBefore").select_option("1")
    summary = []
    for n, row in enumerate(rows, 1):
        find("#irisAfter").select_option(str(n))
        bits = row["bits"]
        fp = (bits[:50] + bits[100:]).count("1")
        fn = bits[50:100].count("0")
        check(fp + fn == TABLE[n-1] and bits[50] == str(int(n <= 8)) and bits[60] == str(int(n >= 6)),
              f"Archive mismatch at stage {n}")
        values = page.evaluate("""() => {
            const text = id => document.getElementById(id).textContent;
            const row = id => [...document.querySelectorAll('#'+id+' td')].map(e=>Number(e.textContent));
            const selected = document.querySelector('#irisStages [aria-pressed=true]');
            return {stage:Number(selected.value), chart:Number(selected.querySelector('strong').textContent),
                total:Number(text('irisTotal')), published:Number(text('irisPublished')),
                fp:Number(text('irisFalse')), fn:Number(text('irisMiss')), D:row('irisD'), S:row('irisS'),
                responses:['iris51','iris61'].map(id=>document.getElementById(id).dataset.response)};
        }""")
        check(values == dict(stage=n, chart=TABLE[n-1], total=fp+fn, published=TABLE[n-1], fp=fp, fn=fn,
                             D=row["D"], S=row["S"], responses=[bits[50], bits[60]]), f"Stage {n}: {values}")
        inspect_objects(find, 1, n, rows[0]["bits"], bits)
        summary.append(values)
    return summary


def negative_controls(context, url, data):
    """Intercept only the archive request in a disposable tab for each negative control."""
    rejected = []
    for name in ("truncated", "invalidBit", "sameTotal", "structure", "wrongPair", "wrongTotal", "wrongKind"):
        changed = deepcopy(data)
        records = changed["authorRecords"]
        if name == "truncated":
            records.pop()
        elif name == "invalidBit":
            records[0]["bits"] = "2" + records[0]["bits"][1:]
        elif name == "sameTotal":
            bits = list(records[-1]["bits"])
            check(bits[61] != bits[95], "Swap must alter individual responses")
            bits[61], bits[95] = bits[95], bits[61]
            records[-1]["bits"] = "".join(bits)
        elif name == "structure":
            records[5]["D"][0] += 1
        elif name == "wrongPair":
            changed["additional"] = 51
        elif name == "wrongTotal":
            changed["publishedErrors"][5] = 20
        else:
            changed["kind"] = "live"
        tab = context.new_page()
        tab.route(url + ARCHIVE[1:], lambda route: route.fulfill(json=changed))
        tab.goto(url + "#iris2022")
        expect(tab.locator("#irisLoading")).to_contain_text("Не удалось проверить")
        expect(tab.locator("#irisLesson")).to_be_hidden()
        check(tab.evaluate("key=>localStorage.getItem(key)", KEY) is None, "Corrupt archive earned credit")
        tab.close()
        rejected.append(name)
    return rejected


def check_browser(engine, url, output):
    requests, failures, screenshots, viewports = [], [], [], []
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(headless=True)
        context = browser.new_context(locale="ru-RU", viewport={"width": 1360, "height": 900})

        def local_only(route):
            req = route.request
            if req.method == "GET" and req.url.startswith(url):
                requests.append(urlsplit(req.url).path)
                route.continue_()
            else:
                failures.append(f"{req.method} {req.url}")
                route.abort()

        context.route("**/*", local_only)
        context.on("weberror", lambda event: failures.append(str(event.error)))
        page = context.new_page()
        page.set_default_timeout(7000)
        page.on("console", lambda msg: failures.append(msg.text) if msg.type == "error" else None)
        find = page.locator

        def press(selector, action="Enter"):
            field = find(selector)
            expect(field).to_be_visible()
            expect(field).to_be_enabled()
            field.focus()
            expect(field).to_be_focused()
            page.keyboard.press(action)

        def answer(valid, count, **answers):
            for name, value in answers.items():
                find(f"#irisForm input[name='{name}']").fill(str(value))
            press("#irisCheck")
            expect(find("#irisFeedback")).to_have_attribute("data-ok", str(valid).lower())
            expect(find("#irisFeedback")).not_to_have_text("")
            for node in ("#irisCount", "#skillIris"):
                expect(find(node)).to_have_text(f"{count} из 4")
            if not valid and answers:
                expect(find("#irisForm [aria-invalid=true]").first).to_be_focused()

        def capture(width, name):
            page.set_viewport_size(dict(width=width, height=900))
            invalid = page.evaluate("""() => [...document.querySelectorAll(
                '#iris2022 :is(button,input,select,table,td,th,dd,legend,.panel), #papers a'
            )].filter(e => {
                const r=e.getBoundingClientRect();
                return r.width && (r.left < -1 || r.right > innerWidth + 1 ||
                   e.scrollWidth > e.clientWidth+1 ||
                   e.matches('button') && (r.width < 24 || r.height < 24));
            }).map(e=>e.id || e.tagName)""")
            check(not invalid and page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                  f"Clipped controls at {width}: {invalid}")
            viewports.append(width)
            if output:
                path = output / f"{engine}-{name}-{width}.png"
                page.screenshot(path=str(path), full_page=True)
                screenshots.append(path.name)

        page.goto(url)
        expect(find("html")).to_have_attribute("data-dispatch", "off")
        expect(find("#loading")).to_be_hidden()
        check(ARCHIVE not in requests, "Iris should be loaded on demand")
        with page.expect_response(url + ARCHIVE[1:]) as reply:
            press("#papers a[href='#iris2022']")
        archive = reply.value.json()
        rows = verify_reference(archive)
        expect(find("#irisLesson")).to_be_visible()
        expect(find("#papers a[href='#iris2022']")).to_have_attribute("aria-current", "page")
        expect(find("#irisCount")).to_have_text("0 из 4")
        expect(find("#irisStages button")).to_have_count(14)
        press("#irisSources summary")
        expect(find("#irisSources a")).to_have_count(2)
        expect(find("#irisSources")).to_contain_text("среднего паттерна")
        press("#irisSources summary")
        stages = inspect_stages(page, rows)
        transitions = inspect_transitions(page, rows)
        press("#irisStages [aria-pressed=true]", "Home")
        expect(find("#irisAfter")).to_have_value("1")
        press("#irisStages [aria-pressed=true]", "ArrowRight")
        expect(find("#irisStages [value='2']")).to_be_focused()
        press("#irisCompare45")
        expect(find("#irisChanges")).to_contain_text("54, 57, 73, 78, 94, 134")
        expect(find("#irisObject")).to_contain_text("Этап 4 — 0 (пропуск)")
        expect(find("#irisObject")).to_contain_text("Этап 5 — 1 (верно)")
        press("#irisObjects [aria-pressed=true]", "ArrowRight")
        expect(find("#irisObjects [value='55']")).to_be_focused()
        press("#irisObjects [aria-pressed=true]", "End")
        expect(find("#irisObject")).to_contain_text("№ 100.")
        find("#irisObjects [value='57']").click()
        expect(find("#irisObject")).to_contain_text("Этап 5 — 0 (пропуск)")
        for width in (320, 390, 1360):
            capture(width, "comparison")
        # Skills are independent. First check a pair with equal totals.
        find("#irisTask").select_option("changes")
        answer(False, 0, equal=12, changed=0, object54=1, object57=0)
        press("#papers a[href='#fig5']")
        expect(find("#papers a[href='#fig5']")).to_have_attribute("aria-current", "page")
        expect(find("#fig5")).to_be_visible()
        expect(find("#irisLesson")).to_be_hidden()
        press("#papers a[href='#iris2022']")
        expect(find("#irisLesson")).to_be_visible()
        expect(find("#irisTask")).to_have_value("changes")
        expect(find("#irisForm input[name=changed]")).to_have_value("0")
        expect(find("#irisObjects [value='57']")).to_have_attribute("aria-pressed", "true")
        answer(False, 0, changed=6, object54=0, object57=1)
        answer(True, 1, object54=1, object57=0)
        find("#irisTask").select_option("minimum")
        answer(False, 1, best=6, total=20, learned=6, lost=9)
        answer(False, 1, total=8, lost=8)
        answer(True, 2, lost=9)
        press("#irisNextTask")
        expect(find("#irisTask")).to_be_focused()
        expect(find("#irisTask")).to_have_value("errors")
        answer(False, 2, false06=5, miss06=3, false14=28, miss14=15)
        for bad in ("", "3,0", "3e0", "-3"):
            answer(False, 2, false06=bad, miss06=5)
        answer(True, 3, false06=3)
        find("#irisTask").select_option("sample")
        for option in ("independent", "optimal", "sequence"):
            press(f"#irisForm input[value='{option}']", "Space")
            answer(option == "sequence", 4 if option == "sequence" else 3)
        find("#irisAfter").select_option("6")
        capture(320, "skills")
        capture(1360, "skills")
        press("#irisCourse")
        expect(find("#skillMeasure")).to_have_text("Ещё не проверено")
        expect(find("#skillInterpret")).to_have_text("Ещё не проверено")
        press("#courseIris")
        expect(find("#irisAfter")).to_have_value("6")
        press("#irisCourse")
        page.reload()
        expect(find("#skillIris")).to_have_text("4 из 4")
        expect(find("#courseIndex")).to_be_visible()
        check(requests.count(ARCHIVE) == 1, "The course overview reread the archive")
        press("#courseIris")
        expect(find("#irisLesson")).to_be_visible()
        expect(find("#irisForm input[name=lost]")).to_have_value("9")
        press("#irisCourse")
        press("#reset")
        press("#cancel")
        expect(find("#skillIris")).to_have_text("4 из 4")
        page.evaluate("localStorage.setItem('test.unrelated','keep')")
        press("#reset")
        press("#forget")
        press("#courseIris")
        expect(find("#irisCount")).to_have_text("0 из 4")
        expect(find("#irisForm input[name=lost]")).to_have_value("")
        check(page.evaluate("k=>!localStorage.getItem(k) && localStorage.getItem('test.unrelated')==='keep'", KEY),
              "Lesson cleanup failed")
        rejected = negative_controls(context, url, archive)
        browser.close()
    check(not failures, str(failures))
    check(set(requests) == COURSE_INDEX | {"/", "/portal.js", "/portal.css", "/guide.css", "/plot.js", "/archive/Fig5.json",
                            "/iris.js", "/iris.css", ARCHIVE}, f"Unexpected requests: {set(requests)}")
    return dict(status="passed", browser=engine, canonical=CANONICAL, stages=stages,
                transitions=transitions, responses=150*len(stages), structure=10*len(stages), rejected=rejected,
                skills=["changes", "minimum", "errors", "sample"], requests=sorted(set(requests)),
                viewports=viewports, screenshots=screenshots)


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
        (args.out / "iris2022.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
