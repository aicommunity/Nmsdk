"""Verify the public component dictionary from the actual local RU help, without a dispatcher."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
from inventory import check_content

ROOT = Path(__file__).resolve().parents[2]
FILES = ("ComponentGuide.json", "properties.json")
BASE = {"/", "/portal.js", "/portal.css", "/plot.js", "/archive/Fig5.json",
        "/guide.css", "/guide.js", "/guide.json"}
EXTRA = {"/components/" + key for key in FILES} | {"/components.js", "/components.css"}
SCOPE = {"type": "Свойство типа", "family": "Свойство группы", "base": "Общее свойство"}


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def source(manual):
    raws = {key: (manual / "ru/components" / key).read_bytes() for key in FILES}
    for data in raws.values():
        check_content(data.decode("utf-8-sig"))
    types, props = [json.loads(data) for data in raws.values()]
    rows = {(x["library"], x["registered"]): x for x in types["components"]}
    groups = {(x["library"], x["registered"]): x["properties"] for x in props["components"]}
    check(len(types["components"]) == len(rows) == len(props["components"]) == 325 and
          rows.keys() == groups.keys() and sum(map(len, groups.values())) == 9680, "Incorrect coverage")
    return raws, rows, groups


def exercise(engine, url, output=None, *, manual=ROOT / "Bin/Help"):
    raw, rows, groups = source(manual)
    errors, requests, screens = [], set(), {}
    visited = 0
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(headless=True)
        context = browser.new_context(locale="ru-RU", viewport={"width": 1280, "height": 900})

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
                path = output / (name + ".png")
                page.screenshot(path=path)
                screens[name] = sha256(path.read_bytes()).hexdigest()

        def fit(label):
            check(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Page overflow " + label)

        def goto(path):
            page.evaluate("path => {location.hash=path}", path)

        def query(text):
            find("#componentQuery").fill(text)
            find("#componentQuery").press("Enter")

        page.goto(url + "#help")
        expect(find("#guideComponents")).to_have_attribute("href", "#components")
        expect(find("#guideContents")).to_be_visible()
        before = page.evaluate("JSON.stringify(localStorage)")
        find("#guideSearch").fill("Delay")
        expect(find("#guideComponents")).to_have_attribute("href", "#components?query=Delay")
        find("#guideSearch").press("Escape")
        expect(find("#guideComponents")).to_have_attribute("href", "#components")
        goto("help/component-property-editor")
        editor = find("#guideArticle #guideEditorComponents")
        expect(editor).to_have_attribute("href", "#components")
        expect(find("#guideComponentEntry")).to_be_hidden()
        shot("editor")
        find("#guideSearch").fill("PGenerator.Delay")
        find("#guideSearch").press("Enter")
        expect(find("#guideComponents")).to_have_attribute("href", "#components?query=PGenerator.Delay")
        expect(find("#guideResults")).to_be_visible()
        check(requests == BASE, "Implicit request before opting in " + str(requests ^ BASE))
        shot("manual-search")
        with page.expect_response(url+"components/"+FILES[0]) as types, \
                page.expect_response(url+"components/"+FILES[1]) as props:
            find("#guideComponents").press("Enter")
        check(types.value.body() == raw[FILES[0]] and props.value.body() == raw[FILES[1]],
              "Embedded reader uses a different edition")
        expect(find("#componentQuery")).to_have_value("PGenerator.Delay")
        expect(find("nav a[href='#help']")).to_have_attribute("aria-current", "page")
        expect(find(".cpCard")).to_have_count(1)
        delay = "#components/PulseLibrary/NPGenerator/Delay"
        find('.cpHits a[href="' + delay + '"]').press("Enter")
        expect(find("#componentsTitle")).to_have_text("NPGenerator · Delay")
        expect(find("#componentSelected")).to_contain_text("0,1 с")
        expect(find("#componentSelected .cpUnit span")).to_have_text("с")
        page.reload()
        expect(find("#componentSelected")).to_be_visible()
        shot("delay")
        page.go_back()
        expect(find("#componentQuery")).to_have_value("PGenerator.Delay")
        expect(find('[data-component="NPGenerator"]')).to_be_focused()
        page.go_back()
        expect(find("#guideResults")).to_be_visible()
        expect(find("#guideSearch")).to_have_value("PGenerator.Delay")
        page.go_back()
        expect(editor).to_be_visible()
        editor.press("Enter")
        expect(find("#componentCount")).to_contain_text("из 325")
        shot("directory")
        query("basiclib")
        expect(find("#componentCount")).to_contain_text("из 13")
        check(set(find("[data-component]").evaluate_all("aa=>aa.map(n=>n.dataset.component)")) ==
              {name for lib, name in rows if lib == "BasicLib"}, "BasicLib matched CvBasicLib")
        query("BasicLib BStatisticSimple.TimeInterval")
        expect(find(".cpCard")).to_have_count(0)
        query("")
        expect(find("#componentCount")).to_contain_text("из 325")
        find("#componentPages a").last.press("Enter")
        expect(find("#componentCount")).to_contain_text("19–36")
        page.go_back()
        expect(find("#componentCount")).to_contain_text("1–18")
        find("#componentPlatform").select_option("windows")
        expect(find("#componentPlatform")).to_be_focused()
        expect(find("#componentCount")).to_contain_text("из 325")
        find("#componentPlatform").select_option("linux")
        expect(find("#componentCount")).to_contain_text("из 322")
        query("UFileDataset")
        expect(find(".cpCard")).to_have_count(0)
        find("#componentPlatform").select_option("exclusive")
        expect(find(".cpCard")).to_have_count(1)
        query("")
        expect(find(".cpCard")).to_have_count(3)
        check(set(find("[data-component]").evaluate_all("aa=>aa.map(n=>n.dataset.component)")) ==
              {r["registered"] for r in rows.values() if not r["linux"]}, "Windows-only set")
        find("#componentLibrary").select_option("BasicLib")
        expect(find("#componentLibrary")).to_be_focused()
        find('[data-component="UFileDataset"]').press("Enter")
        expect(find(".cpSummary .cpLimited")).to_have_text("Только Windows")
        find("#componentFindProperty").fill("CurrentSample")
        expect(find(".cpProp")).to_have_count(1)
        find("[data-property='CurrentSample']").press("Enter")
        expect(find("#componentSelected")).to_contain_text("NumSamples")
        page.go_back()
        expect(find("#componentFindProperty")).to_have_value("CurrentSample")
        expect(find("[data-property='CurrentSample']")).to_be_focused()
        find("#componentFindProperty").press("Escape")
        expect(find("#componentFindProperty")).to_have_value("")
        page.go_back()
        expect(find("#componentLibrary")).to_have_value("BasicLib")
        expect(find("#componentPlatform")).to_have_value("exclusive")
        find("#componentForm a").press("Enter")
        expect(find("#componentPlatform")).to_have_value("")
        page.set_viewport_size({"width": 320, "height": 830})
        find("#componentFamily").select_option("article")
        expect(find(".cpCard")).to_have_count(4)
        expect(find("#componentGroupLabel")).to_have_text("Параметрические модели для научных экспериментов")
        fit("mobile family")
        query("NArticleNeuron.Mode")
        expect(find(".cpHits a[href$='/Mode']")).to_have_count(4)
        ids = {key for key, row in rows.items() if row["cpp"] == "NArticleNeuron"}
        expected = {"#components/"+lib+"/"+name+"/Mode" for lib, name in ids}
        check(set(find(".cpHits a[href$='/Mode']").evaluate_all("aa=>aa.map(a=>a.hash)")) == expected,
              "Mixed registrations for one C++ class")
        fit("mobile query")
        shot("mobile")
        find(".cpHits a[href='#components/PulseLibrary/NArticleNeuron/Mode']").press("Enter")
        expect(find("#componentSelected")).to_contain_text("ThresholdOff")
        expect(find("#componentSelected")).to_contain_text("Ns = 1")
        fit("mode")
        shot("mode")
        find(".cpGroup a[href='#help/component-property-editor']").press("Enter")
        expect(editor).to_be_visible()
        fit("editor")
        # Walk every real component link and check the rendered dictionary, including
        # shared properties, against the independently selected library/registration.
        for pair, row in rows.items():
            path = "#components/" + "/".join(pair)
            goto(path)
            expect(find("#componentsTitle")).to_have_text(row["registered"])
            actual = find("#componentsBody").evaluate("""root=>{
              const text=(node,sel)=>node.querySelector(sel)?.textContent||'';
              return {
                fit:document.documentElement.scrollWidth<=innerWidth,
                ids:[...root.querySelectorAll('.cpIds dd')].map(n=>n.textContent),
                condition:text(root,'.cpSummary .cpLimits p'), purpose:text(root,'.cpSummary > p'),
                rows:[...root.querySelectorAll('.cpProp')].map(n=>[
                  n.querySelector('[data-property]').hash,text(n,'p'),text(n,'.cpLimits p'),
                  text(n,'.cpUnit span'),text(n,'.cpTag')])
              };
            }""")
            check(actual["fit"] and actual["ids"] == [*pair, row["cpp"]] and
                  actual["purpose"] == row["purpose"] and actual["condition"] == row["limit"], path)
            expected = [[path+"/"+p["property"], p["meaning"], p["limits"], p["unit"], SCOPE[p["scope"]]]
                        for p in groups[pair]]
            check(sorted(actual["rows"]) == sorted(expected), "Wrong property for " + path)
            visited += len(expected)
        for key in ["BasicLib/NPGenerator/Delay", "PulseLibrary/NPGenerator/Mode",
                    "PulseLibrary/NPGenerator/delay", "PulseLibrary/NPGenerator/Delay/extra",
                    "PulseLibrary/Unknown", "?library=NotAvailable", "?page=0", "?page=2&page=1"]:
            goto("components" + ("" if key.startswith("?") else "/") + key)
            expect(find("#componentsTitle")).to_have_text("Адрес не найден")
            expect(find(".cpProp,.cpSummary,.cpCard")).to_have_count(0)
        check(page.evaluate("JSON.stringify(localStorage)") == before, "Progress changed")
        # A non-public edition must fail before any component or property is indexed.
        for filename in FILES:
            altered = json.loads(raw[filename])
            altered["published"] = False
            text = json.dumps(altered, ensure_ascii=False)
            try:
                check_content(text)
            except ValueError:
                pass
            else:
                raise AssertionError("Publication gate did not detect the forbidden marker")
            target = url + "components/" + filename
            page.route(target, lambda route: route.fulfill(status=200, content_type="application/json", body=text))
            page.reload()
            expect(find("#componentsTitle")).to_have_text("Справочник недоступен")
            expect(find(".cpProp,.cpSummary,.cpCard,#componentQuery")).to_have_count(0)
            page.unroute(target)
        page.goto(url + delay)
        page.reload()
        expect(find("#componentSelected")).to_be_visible()
        browser.close()
    check(requests == BASE | EXTRA, str(requests ^ (BASE | EXTRA)))
    check(not errors, str(errors))
    return dict(browser=engine, status="passed", components=len(rows),
                properties=visited, requests=sorted(requests), deniedCopies=len(FILES),
                sha256={k: sha256(v).hexdigest() for k, v in raw.items()}, screens=screens)


if __name__ == "__main__":
    from browser_fig5 import serve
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
        (args.out / "report.json").write_text(report + "\n", encoding="utf-8")
    print(report)
