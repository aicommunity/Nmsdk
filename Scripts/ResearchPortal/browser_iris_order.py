"""Read the IrisOrder contrast through the UI and compare with the stored order150 run."""
import argparse
from pathlib import Path
import json

from playwright.sync_api import expect, sync_playwright

from browser_fig5 import serve
import iris_order as order
import iris_protocol as iris


def compare(engine, url, output):
    reference = order.verify()
    rows = iris.read_json(order.RUNS, "independent records")["order150"]["sequence"]["stages"]
    archive = iris.read_json(iris.ARCHIVE, "archive")["authorRecords"]
    issues, changes, shots = [], [], {}
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(headless=True)
        page = browser.new_page(viewport={"width": 1360, "height": 900}, locale="ru-RU")
        page.context.on("weberror", lambda e: issues.append(str(e.error)))

        def local(route):
            request = route.request
            if request.method == "GET" and request.url.startswith(url):
                return route.continue_()
            issues.append(request.url)
            route.abort()

        page.route("**/*", local)
        find = page.locator
        page.goto(url + "#course")
        find("#courseIris").click()
        expect(find("#irisLesson")).to_be_visible(timeout=12000)
        expect(find("#irisCompareOrder")).to_be_enabled()
        find("#irisCompareOrder").focus()
        expect(find("#irisCompareOrder")).to_be_focused()
        page.keyboard.press("Enter")
        expect(find("#irisBefore")).to_have_value("order")
        expect(find("#irisAfter")).to_have_value("14")
        expect(find("#irisOrderConditions")).to_be_visible()
        expect(find("#irisCompareTotals")).to_contain_text("43 → 43")
        expect(find("#irisChanges")).to_contain_text("62, 96")
        expect(find("#irisObject")).to_contain_text("IrisOrder — 0 (пропуск). Iris2022 — 1 (верно)")
        find('#irisObjects button[value="96"]').click()
        expect(find("#irisObject")).to_contain_text("IrisOrder — 1 (верно). Iris2022 — 0 (пропуск)")
        for width in (320, 390, 1360):
            page.set_viewport_size(dict(width=width, height=800))
            invalid = page.evaluate("""() => [...document.querySelectorAll(
                '#iris2022 :is(button,input,select,table,td,th,dd,legend,.panel), #papers a'
            )].filter(e => {
                const r=e.getBoundingClientRect();
                return r.width && (r.left < -1 || r.right > innerWidth+1 || e.scrollWidth > e.clientWidth+1);
            }).map(e=>e.id || e.tagName)""")
            iris.require(not invalid and page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                         f"Clipping at {width}: {invalid}")
            if output:
                path = output / f"order-{width}.png"
                find("section[aria-labelledby=irisIndividual]").screenshot(path=path)
                shots[path.name] = iris.digest(path.read_bytes())
        for n, (a, b) in enumerate(zip(rows, archive), 1):
            find("#irisAfter").select_option(str(n))
            expect(find("#irisCompareTotals")).to_contain_text(
                f"Этап {n}. IrisOrder → Iris2022. Ошибки {a['fp']+a['fn']} → {iris.PUBLISHED[n-1]}")
            for start in (1, 51, 101):
                find("#irisRange").select_option(str(start))
                seen = find("#irisObjects button").evaluate_all("""buttons => buttons.map(b => [
                    Number(b.value), b.lastElementChild.textContent, b.dataset.changed==='true'
                ])""")
                iris.require(len(seen) == 50, "Missing row")
                for i, (number, pair, changed) in enumerate(seen, start):
                    expected, saved = a["bits"][i-1], b["bits"][i-1]
                    iris.require(i == number and pair == expected+"→"+saved and changed == (expected != saved),
                                 f"Wrong pair at stage {n}, object {i}")
                    if changed:
                        changes.append([n, i, int(expected), int(saved)])
        iris.require(changes == reference["changes"], "Wrong change list")
        find("#irisCompare45").press("Enter")
        expect(find("#irisOrderConditions")).to_be_hidden()
        expect(find("#irisChanges")).to_contain_text("54, 57, 73, 78, 94, 134")
        expect(find("#irisCount")).to_have_text("0 из 4")
        for task, values, messages in [
            ("changes", dict(equal=12, changed=6, object54=1, object57=0), ["54, 94 и 134", "57, 73 и 78"]),
            ("errors", dict(false06=3, miss06=5, false14=28, miss14=15), ["45 решений", "40 ошибок", "пять прежних"])
        ]:
            find("#irisTask").select_option(task)
            for name, value in values.items():
                find(f"#irisForm input[name={name}]").fill(str(value))
            find("#irisCheck").press("Enter")
            for message in messages:
                expect(find("#irisFeedback")).to_contain_text(message)
        expect(find("#irisCount")).to_have_text("2 из 4")
        iris.require(not issues, str(issues))
        browser.close()
    return dict(status="passed", browser=engine, changes=changes, compared=2100,
                recordsSha256=reference["recordsSha256"], screenshots=shots)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"), required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    with serve(args.exe.resolve()) as origin:
        report = compare(args.browser, origin, args.out)
    if args.out:
        (args.out/"iris-order.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print(args.browser, report["status"], report["changes"])
