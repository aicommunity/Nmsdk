"""Walk the public research catalog in an isolated browser, without a dispatcher."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

CATALOG = Path(__file__).resolve().parents[2] / "App/ResearchPortal/web/ScienceCatalog.json"


def check(ok, message):
    if not ok:
        raise AssertionError(message)


def exercise(engine, url, output, *, preview=None):
    raw = CATALOG.read_bytes()
    book = json.loads(raw)
    decisions = CATALOG.with_name("ScienceDecisions.json").read_bytes()
    quiz = json.loads(decisions)["items"]
    answers = {}
    cases = {item["id"]: (work, item) for work in book["works"] for item in work["experiments"]}
    check(len(cases) == 49, "Review the new edition before adjusting this control")
    errors, requests, screens = [], set(), {}
    common = {"/", "/portal.css", "/guide.css", "/portal.js", "/plot.js", "/archive/Fig5.json"}
    science = {"/research.js", "/research.css", "/ScienceCatalog.json", "/ScienceDecisions.json"}
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(headless=True)
        context = browser.new_context(locale="ru-RU", viewport={"width": 1280, "height": 900})

        def restrict(route):
            link = route.request.url
            if urlsplit(link).netloc == urlsplit(url).netloc and link.startswith(url) and route.request.method == "GET":
                requests.add(urlsplit(link).path)
                if preview:
                    preview(route)
                else:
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
            check(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Overflow " + label)

        def go(key):
            page.evaluate("key => {location.hash='research/'+key}", key)
            expect(find('.rsCase[data-study="' + key + '"]')).to_be_visible()

        def state():
            return page.evaluate("JSON.stringify(localStorage)")

        page.goto(url + "#fig5")
        expect(find("#loading")).to_be_hidden()
        check(requests == common, "Unexpected requests before navigation " + str(requests ^ common))
        before = state()
        with page.expect_response(url + "ScienceCatalog.json") as receipt, \
                page.expect_response(url + "ScienceDecisions.json") as key_file:
            find('#papers [href="#research"]').press("Enter")
        check(receipt.value.body() == raw and key_file.value.body() == decisions, "Wrong edition")
        expect(find(".rsWork")).to_have_count(len(book["works"]))
        expect(find(".rsQuestion")).to_have_count(len(cases))
        shot("catalog")
        expect(find(".rsQuestion")).to_have_count(49)
        expect(find(".rsWork")).to_have_count(12)
        find("#researchSearch").fill("N02SIZE")
        find("#cableOpen").press("Enter")
        expect(find("#cable110")).to_be_visible()
        expect(find("#cable110 .rsTable")).to_have_count(4)
        expect(find("#cable110 .rsTable").first.locator("tbody tr")).to_have_count(6)
        expect(find("#cableAnswer")).to_be_hidden()
        for n in ("", "01", "3,0", "7", "2"):
            find("#cableFirst").fill(n)
            find("#cableFirst").press("Enter")
            expect(find("#cableFirst")).to_have_attribute("aria-invalid","true")
            expect(find("#cableAnswer")).to_be_hidden()
        find("#cableFirst").fill("3")
        find("#cableCheck").press("Enter")
        expect(find("#cableFeedback")).to_contain_text("Выберите вывод")
        for choice in ("speed","endpoint"):
            find('[name=cableReason][value='+choice+']').check()
            find("#cableCheck").press("Enter")
            expect(find("#cableFeedback")).to_contain_text("Число строк верно")
            expect(find("#cableAnswer")).to_be_hidden()
        find("[value=position]").press("Space")
        find("#cableCheck").press("Enter")
        expect(find("#cableAnswer")).to_be_visible()
        expect(find("#cableFeedback")).to_have_attribute("data-state","ok")
        expect(find("#cableAnswer")).to_contain_text("не устанавливает")
        for detail in find("#cable110 summary").all():
            detail.press("Enter")
        expect(find("#cable110")).to_contain_text("0,25 мс")
        expect(find(".rsSource a[href^='https:']")).to_have_count(1)
        check("id=110&" in find(".rsSource a[href^='https:']").get_attribute("href"), "Cable reference")
        geometry=[]
        for width in (320,390,940,1024,1360):
            page.set_viewport_size(dict(width=width,height=900))
            bounds=page.evaluate("""() => ({
                width:innerWidth, scroll:document.documentElement.scrollWidth,
                clipped:Array.from(document.querySelectorAll('#research table, #research .panel, #research fieldset, #research button')).filter(e=>e.scrollWidth>e.clientWidth+1).length
            })""")
            check(bounds["scroll"] <= width+1 and not bounds["clipped"], str(bounds))
            geometry.append(bounds)
            if width in (320,1360):
                page.evaluate("window.scrollTo(0,0)")
                shot("cable-" + str(width))
        find("#cableFirst").fill("2")
        expect(find("#cableAnswer")).to_be_hidden()
        find("#cable110 .quiet").press("Enter")
        expect(find("#cableFirst")).to_have_value("")
        expect(find("#cableFirst")).to_be_focused()
        find(".rsSource [href='#research']").press("Enter")
        expect(find("#researchSearch")).to_have_value("N02SIZE")
        expect(find("#cableOpen")).to_be_focused()
        page.set_viewport_size({"width": 1280, "height": 900})
        find("#researchWork").select_option("5")
        find("#researchType").select_option("comparison")
        find("#researchSearch").fill("N02SIZE")
        expect(find(".rsQuestion")).to_have_count(1)
        find(".rsQuestion").press("Enter")
        expect(find("#researchLength")).to_have_value("4")
        page.go_back()
        expect(find("#researchSearch")).to_have_value("N02SIZE")
        expect(find(".rsQuestion")).to_be_focused()
        find("#researchSearch").fill("неизвестный-запрос")
        expect(find(".rsQuestion")).to_have_count(0)
        find(".rsFilters button").click()
        find("#researchOnly").check()
        expect(find(".rsQuestion")).to_have_count(2)
        check(find(".rsQuestion").evaluate_all("aa=>aa.map(a=>a.dataset.study)") == ["28.01", "30.01"],
              "Only two independent lessons are available")
        visited = {}
        for width in (1280, 320):
            page.set_viewport_size({"width": width, "height": 900})
            fit("filtered " + str(width))
            visited[width] = []
            answers[width] = {"ok": 0, "retry": 0}
            for key, (work, item) in cases.items():
                go(key)
                details = find("#research").evaluate("""root=>{
                    root.querySelectorAll('details').forEach(element=>element.open=true);
                    const text = root.innerText;
                    return [text, [...root.querySelectorAll('aside a[target]')].map(a=>a.getAttribute('href')),
                            root.querySelector('.rsAnswer').hidden,root.querySelectorAll('.rsLoc li').length,
                            [...root.querySelectorAll('.rsPractice a')].map(a=>a.hash)];
                }""")
                text, hrefs, hidden, markers, links = details
                check(item["question"] in text and work["title"] in text and hidden and
                      "undefined" not in text and "[object Object]" not in text, "Missing content " + key)
                check(all(book["evidenceLabels"][e] in text for e in item["evidence"]), "Missing table " + key)
                check(markers == len(item["markers"]) and
                      hrefs == list(filter(None, (work["sourceUrl"], work["bibliography"], item["url"]))),
                      "Missing source " + key)
                check(links == ([item["lesson"]] if "lesson" in item else []), "Practice " + key)
                if key == "05.02":
                    check("На листе 7 авторской редакции 2012 года" in text and "значение Nₚ равно 3" in text,
                          "Author edition and graph 05.02")
                if key == "28.08":
                    observed = find(".rsCase details table tbody tr").evaluate_all(
                        "rows=>rows.map(row=>Array.from(row.cells,cell=>cell.textContent))")
                    expected = [[method, gain, off, count]
                                for gain, off, counts in [("0,3","1",["3"]*6), ("1","4",["11","11","10","10","11","11"])]
                                for method, count in zip(("MATLAB","Article","Bio","Bio2","BioMidpoint","Bio2Midpoint"),counts)]
                    check(observed == expected, "CSNM 28.08: implementations and gain")
                task = quiz[key]
                check(task["question"] in text, "Missing decision " + key)
                test = find("#researchDecision")
                expect(test.locator("legend")).to_have_text(task["question"])
                expect(test.locator("label span")).to_have_text([o["text"] for o in task["options"]])
                choices = test.locator('input[name="conclusion"]')
                feedback = find("#researchReasoning")
                expect(feedback).to_be_empty()
                if task["basis"]:
                    if key == "02.01":
                        test.evaluate("form=>form.closest('article').querySelectorAll('details').forEach(d=>d.open=false)")
                        find("#researchBasis").press("Enter")
                        expect(find(".rsCase details[open]")).to_have_count(len(task["basis"]))
                        expect(find(".rsCase details summary").first).to_be_focused()
                else:
                    expect(find("#researchBasis")).to_have_count(0)
                outcomes = test.evaluate("""form=>{
                    const radios=[...form.querySelectorAll('input[name=conclusion]')];
                    const result=form.querySelector('#researchReasoning');
                    const apply=form.querySelector('#researchDecide');
                    const states=[];
                    const read=()=>[result.dataset.state||'',result.textContent];
                    apply.click(); states.push(read());
                    for(const r of radios){
                        r.click(); states.push(read());
                        apply.click(); states.push(read());
                    }
                    return states;
                }""")
                check(outcomes[0][0] == "empty", "Empty answer " + key)
                for i, option in enumerate(task["options"]):
                    right = i == task["answer"]
                    outcome, message = outcomes[2*i+2]
                    check(outcomes[2*i+1] == ["", ""] and outcome == ("ok" if right else "retry")
                          and message.endswith(option["feedback"]), "Reasoning " + key)
                    answers[width][outcome] += 1
                check(not find("#researchSolution").is_visible(), "Answer was automatically revealed")
                if key == "02.01":
                    choices.nth(task["answer"]).press("Space")
                    find("#researchDecide").press("Enter")
                    expect(feedback).to_have_attribute("data-state", "ok")
                    test.evaluate("form=>form.scrollIntoView({block:'center'})")
                    shot("reason-" + str(width))
                fit("decision " + key)
                find("#researchAgain").press("Enter")
                expect(choices.first).to_be_focused()
                expect(feedback).to_be_empty()
                expect(test.locator(":checked")).to_have_count(0)
                find("#researchReveal").press("Enter")
                expect(find("#researchSolution")).to_be_visible()
                explanation = find("#researchSolution").text_content()
                check(all(item[k] in explanation for k in ("observation", "interpretation", "limit")), "Verdict " + key)
                fit(key + " at " + str(width))
                find("#researchReveal").press("Enter")
                expect(find("#researchSolution")).to_be_hidden()
                visited[width].append(key)
            go("05.02")
            find("#researchWindow").select_option("50")
            expect(find(".rsMarks button")).to_have_count(4)
            find(".rsMarks button").first.press("Enter")
            expect(find("#researchEvents")).to_contain_text("4164")
            expect(find("#researchEvents")).to_contain_text("20,5 мс")
            find("#researchWindow").select_option("200")
            expect(find(".rsMarks button")).to_have_count(8)
            find(".rsDiagram").evaluate("el=>el.scrollIntoView({block:'start'})")
            shot("measurement-" + str(width))

            def answer(paper, single, composite, reason, expected):
                for part, value in [("Paper", paper), ("Signal", single), ("Composite", composite)]:
                    find("#research" + part).fill(str(value))
                find('input[name="researchReason"][value="' + reason + '"]').check()
                find("#researchCheck").press("Enter")
                expect(find("#researchFeedback")).to_have_attribute("data-state", expected)
                fit("answer " + str(width))

            answer(4, 4, 4, "joint", "retry")
            answer(3, 4, 3, "joint", "retry")
            answer(3, 4, 4, "one", "retry")
            answer(3, 4, 4, "joint", "ok")
            find("#researchLength").select_option("1")
            expect(find("#researchPaper")).to_have_value("")
            expect(find("#researchFeedback")).to_be_empty()
            expect(find(".rsMarks button")).to_have_count(15)
            answer(7, 7, 8, "joint", "retry")
            answer(7, 8, 7, "joint", "ok")
            find("#researchReveal").press("Enter")
            shot("solution-" + str(width))
        check(state() == before and requests == common | science, "Unexpected progress or requests")
        page.goto(url + "#research/05.02")
        page.reload()
        expect(find("#researchLength")).to_have_value("4")
        page.evaluate("location.hash='research/99.99'")
        expect(find("#researchTitle")).to_have_text("Задание не найдено")
        expect(find(".rsCase")).to_have_count(0)
        for key, target in [("28.01", "#fig5"), ("30.01", "#irisLesson")]:
            go(key)
            choice = quiz[key]["answer"]
            radio = find('#researchDecision input[name="conclusion"]').nth(choice)
            radio.press("Space")
            find("#researchDecide").press("Enter")
            expect(find("#researchReasoning")).to_have_attribute("data-state", "ok")
            find(".rsPractice a").click()
            expect(find(target)).to_be_visible()
            page.go_back()
            expect(radio).to_be_checked()
            expect(find("#researchReasoning")).to_have_attribute("data-state", "ok")
            page.reload()
            expect(find("#researchDecide")).to_be_visible()
            expect(find("#researchReasoning")).to_be_empty()
            expect(radio).not_to_be_checked()
        expect(find("#warning")).to_be_hidden()
        # A mismatched exercise must never be shown with a different measurement table.
        corruption = ("source", "duplicate", "range", "missing")
        for reason in corruption:
            altered = json.loads(decisions)
            rows = altered["items"]
            row = rows["02.01"]
            if reason == "source":
                row["basis"] = ["Fig5"]
            elif reason == "duplicate":
                row["options"][0]["text"] = row["options"][1]["text"]
            elif reason == "range":
                row["answer"] = 3
            else:
                del rows["02.01"]
            page.route("**/ScienceDecisions.json", lambda route: route.fulfill(json=altered), times=1)
            page.goto(url + "#research/02.01")
            page.reload()
            expect(find("#researchBody")).to_contain_text("Не удалось прочитать каталог")
            expect(find("#researchDecision")).to_have_count(0)
            expect(find("#researchSolution")).to_have_count(0)
        page.reload()
        expect(find("#researchDecision")).to_be_visible()
        expect(find("#researchReasoning")).to_be_empty()
        browser.close()
    expected = common | science | {"/iris.js", "/iris.css", "/archive/Iris2022.json"}
    check(requests == expected, str(requests ^ expected))
    check(not errors, str(errors))
    return dict(browser=engine, status="passed", preview=bool(preview), visited=visited, cable=geometry,
                rejected=corruption, answers=answers, decisionsSha256=sha256(decisions).hexdigest(),
                requests=sorted(requests), screens=screens, catalogSha256=sha256(raw).hexdigest())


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
