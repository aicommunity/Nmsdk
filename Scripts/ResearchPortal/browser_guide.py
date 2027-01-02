"""Walk the embedded local manual and exercise its links without a dispatcher."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
from browser_fig5 import COURSE_INDEX, check, serve
from guide_bundle import compile_guide


def exercise(engine, url, output):
    book, text, _ = compile_guide()
    errors, requests, screens = [], set(), {}
    viewport = {"width": 1280, "height": 880}
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(headless=True)
        context = browser.new_context(locale="ru-RU", viewport=viewport)

        def restrict(route):
            link = route.request.url
            if link.startswith(url) and route.request.method == "GET":
                requests.add(urlsplit(link).path)
                route.continue_()
            else:
                errors.append(link)
                route.abort()

        context.route("**/*", restrict)
        page = context.new_page()
        page.set_default_timeout(6500)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        find = page.locator

        def shot(name):
            if output:
                path = output/(name+".png")
                page.screenshot(path=path)
                screens[name] = sha256(path.read_bytes()).hexdigest()

        def fit(label):
            check(page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                  "Page exceeds viewport at "+label)

        def navigate(path):
            page.evaluate("path => {location.hash = path}", "help/"+path)

        def search(query):
            find("#guideSearch").fill(query)
            find("#guideSearch").press("Enter")
            expect(find("#guideTitle")).to_have_text("Результаты поиска")
            expect(find("#guideResults")).to_have_js_property("hidden", False)

        with page.expect_response(url+"guide.json") as receipt:
            page.goto(url+"#help")
        check(receipt.value.body() == text.encode("utf-8"), "Unexpected embedded guide")
        expect(find("#guideContents a")).to_have_count(len(book["pages"])+1)
        expect(find("nav a[href='#help']")).to_have_attribute("aria-current", "page")
        shot("contents")
        page.set_viewport_size(dict(width=320, height=680))
        fit("contents")
        shot("compact")
        seen, links = {}, set()
        for key, source in book["pages"].items():
            navigate(key)
            expect(find("#guideTitle")).to_have_text(source["title"])
            expect(find("#guideReader")).to_be_visible()
            outline = find("#guideOutline a").evaluate_all("aa => aa.map(a=>[a.hash,a.textContent])")
            check(outline == [["#help/"+key+"/"+e["id"], e["title"]] for e in source["entries"][1:]],
                  "Inconsistent outline "+key)
            actual = find("#guideArticle h2,#guideArticle h3").evaluate_all(
                "ee=>ee.map(e=>[e.id,e.tagName,e.textContent.trim().replace(/\\s+/g,' ')])")
            expected = [["guide-"+e["id"], "H"+str(e["level"]), e["title"]] for e in source["entries"][1:]]
            check(actual == expected, "Missing section "+key)
            manual_links = find("#guideArticle a:not([data-zoom])").evaluate_all("aa => aa.map(a=>a.hash)")
            if key == "component-property-editor":
                expect(find("#guideArticle #guideEditorComponents")).to_have_attribute("href", "#components")
                manual_links.remove("#components")
            links.update(manual_links)
            page.wait_for_function("() => [...document.querySelectorAll('#guideArticle img')].every(i=>i.complete)")
            figures = find("#guideArticle img").evaluate_all(
                "ee=>ee.map(e=>[e.getAttribute('src'),e.naturalWidth,e.naturalHeight,e.alt])")
            for path, w, h, alt in figures:
                name = Path(path).stem
                meta = book["figures"][name]
                check(alt and w == meta["width"] and h == meta["height"], "Image unavailable "+name)
                seen[name] = [w, h]
            fit(key)
        check(set(seen) == set(book["figures"]), "Missing image")
        valid = {"#help/"+name for name in book["pages"]}
        valid.update("#help/"+name+"/"+entry["id"] for name, row in book["pages"].items()
                     for entry in row["entries"])
        check(links and links.issubset(valid), "Broken cross-links "+str(links-valid))
        navigate("training")
        item = find("#guideArticle a[data-zoom='catalog']")
        item.focus()
        item.press("Enter")
        expect(find("#guideFigure")).to_be_visible()
        expect(find("#guideBig")).to_have_attribute("alt", book_alt := item.locator("img").get_attribute("alt"))
        expect(find("#guideCaption")).to_have_text(book_alt)
        fit("enlarged figure")
        page.keyboard.press("Escape")
        expect(find("#guideFigure")).not_to_be_visible()
        expect(item).to_be_focused()
        page.set_viewport_size(viewport)
        navigate("console/example")
        expect(find("#guide-example")).to_be_focused()
        expect(find("#guideArticle pre")).to_have_count(2)
        shot("console")
        destinations = {}
        for group, manual in (("switches", "console"), ("guiSwitches", "gui-start"),
                              ("serviceSwitches", "service-start")):
            for key, target in book[group].items():
                for anchor in target if isinstance(target, list) else [target]:
                    destinations.setdefault(key, set()).add((manual, anchor))
        check(len(destinations["--workspace"]) == len(destinations["--config"]) == 3, "Shared switches")
        check(destinations["-s"] != destinations["-S"], "Option case")
        for key, targets in destinations.items():
            for manual, target in sorted(targets):
                search(key)
                expect(find("#guideResults a")).to_have_count(len(targets))
                result = find(f'#guideResults a[href="#help/{manual}/{target}"]')
                expect(result).to_have_count(1)
                result.press("Enter")
                expect(find("#guideTitle")).to_have_text(book["pages"][manual]["title"])
                expect(find("#guide-"+target)).to_be_focused()
        search("PGenerator.Delay")
        target = find('#guideResults a[href^="#help/neuron-lab/"]').first
        expect(target).to_be_visible()
        shot("search")
        target.press("Enter")
        expect(find("#guideTitle")).to_have_text(book["pages"]["neuron-lab"]["title"])
        find("#guideBack").click()
        expect(find("#guideSearch")).to_have_value("PGenerator.Delay")
        expect(target).to_be_visible()
        find("#guideSearch").press("Escape")
        expect(find("#guideContents")).to_be_visible()
        for term, message in (("--unknown", "Ключ не найден"), ("<b>без результата</b>", "Ничего не найдено")):
            search(term)
            expect(find("#guideResults a")).to_have_count(0)
            expect(find("#guideStatus")).to_contain_text(message)
        for invalid in ("constructor", "__proto__", "index/not-a-section", "search/%FF"):
            navigate(invalid)
            expect(find("#guideStatus")).to_contain_text("Раздел не найден")
        navigate("portal-runs/schedule")
        expect(find("#guide-schedule")).to_be_focused()
        page.reload()
        expect(find("#guide-schedule")).to_be_focused()
        expect(find("#guideOutline [aria-current]")).to_have_attribute("href", "#help/portal-runs/schedule")
        find("#guideBack").click()
        find("#guideContents a[href='#help/fig5-archive']").click()
        expect(find("#guideFig5")).to_be_visible()
        find("#guideFig5 a[href='#fig5']").click()
        expect(find("#plot .signal")).to_have_count(2)
        find("nav a[href='#course']").click()
        expect(find("#courseIndex")).to_be_visible()
        for skill in ("Measure", "Interpret"):
            expect(find("#skill"+skill)).to_have_text("Ещё не проверено")
        browser.close()
    expected = COURSE_INDEX | {"/", "/portal.js", "/portal.css", "/plot.js", "/archive/Fig5.json",
                "/guide.css", "/guide.js", "/guide.json"}
    expected.update("/guide/"+name+".png" for name in book["figures"])
    check(requests == expected, "Request set changed "+str(requests ^ expected))
    check(not errors, str(errors))
    return dict(browser=engine, status="passed", pages=len(book["pages"]), figures=seen,
                headings=sum(len(v["entries"]) for v in book["pages"].values()),
                keys=len(book["switches"]), guiKeys=len(book["guiSwitches"]),
                serviceKeys=len(book["serviceSwitches"]), uniqueKeys=len(destinations),
                optionTargets=sum(map(len, destinations.values())), links=len(links), requests=sorted(requests),
                screens=screens, guideSha256=sha256(text.encode("utf-8")).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", required=True, type=Path)
    parser.add_argument("--browser", choices=("chromium", "firefox"), required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    with serve(args.exe.resolve(strict=True)) as url:
        data = exercise(args.browser, url, args.out)
    report = json.dumps(data, ensure_ascii=False, indent=2)
    if args.out:
        (args.out/"guide.json").write_text(report+"\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
