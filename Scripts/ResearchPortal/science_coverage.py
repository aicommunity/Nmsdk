"""Reverse coverage of publications in the portal. Static and read-only, no Git or model runs."""
import argparse
from collections import Counter
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
CORE = ("main.cpp","Portal.qrc","web/index.html","web/portal.js")
# Seal the files that ship, including free text, independently of the internal registry.
# Review changes to sources, disclosure and wording before updating this allowlist.
EDITION = {
    "web/ScienceDecisions.json": "eb27b6ec4599a3eeb8270c8fed251f600abf94712927e056b383ba6f4985b7f7",
    "web/research.js": "e14464cd06182470b84dcbf62d904227693e92d3c4f22da7033259f4d2bb416e",
    "web/research.css": "1d7b2aabeaa20b9271cdfb5f18a3393be7c79bb2bf5b4bace40ba04527b4e832",
    "web/ScienceCatalog.json": "921448e5a11c1054f54d0d201f6fb623cd7e158b0f49177d37d0f7bfb44d77fa",
}
PUBLIC = {2,3,5,8,15,23,28,29,30,31,34,41}
PRACTICE = {"28.01":"#fig5", "30.01":"#iris2022"}
STATUS = {"records":31, "context":4, "configuration":3, "disputed":3, "reconstructed":2, "contrast":6}
ALLOW = ("index.html portal.css portal.js dispatch.js plot.js "
       "course.js course-model.js course.css course.json course-starter.json course-proof.js course-developer.js "
       "iris.js iris.css network.js network.css "
         "guide.js guide.css guide.json components.js components.css components/ComponentGuide.json "
         "components/properties.json").split()


def need(ok, what):
    # All diagnostics are fixed messages. No raw fields or paths from unapproved input.
    if not ok:
        raise ValueError(what)


def digest(content):
    return hashlib.sha256(content.replace(b"\r\n",b"\n")).hexdigest()


def unique(pairs):
    pairs = list(pairs)
    result = dict(pairs)
    need(len(result) == len(pairs), "Повтор ключа")
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def ui_files(root):
    portal = root/"App/ResearchPortal"
    return {f:(portal/f).read_text(encoding="utf-8") for f in (*CORE,*EDITION) if (portal/f).is_file()}


class Menu(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids, self.options, self.active = Counter(), Counter(), None
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        info = dict(attrs)
        if "id" in info:
            self.ids[info["id"]] += 1
        if info.get("id") == "papers":
            self.active = tag
        if self.active and tag == "a":
            self.options[info.get("href")] += 1

    def handle_endtag(self, tag):
        if tag == self.active:
            self.active = None


def resources(files, complete):
    aliases = set(ALLOW)
    if complete:
        aliases.update(k[4:] for k in EDITION)
    expect = {a:"web/"+a for a in aliases}
    for a in ("components/ComponentGuide.json","components/properties.json"):
        expect[a] = "../../Bin/Help/ru/"+a
    xml = ET.fromstring(files["Portal.qrc"])
    groups = list(xml)
    need(len(groups) == 1 and groups[0].get("prefix") == "/portal", "Контейнер ресурсов")
    pairs = [(node.get("alias"),node.text) for node in groups[0] if node.tag == "file"]
    need(len(pairs) == len(groups[0]) and unique(pairs) == expect, "Состав ресурсов Qt")
    main = files["main.cpp"]
    types = unique(re.findall(r'\{\s*"/([^"]+)"\s*,\s*"([^"]+)"\s*\}',main))
    extra = re.findall(r'(?:resources|types)\.insert\(\s*"/([^"]+)"',main)
    # The selectable build reads the manual through the same verified table as
    # every other page. Historical pilot snapshots opened the manual separately.
    separate = {"dispatch.js"}
    if "#ifdef NMSDK_PORTAL_COMPONENTS" not in main:
        separate.add("guide.json")
    else:
        need('resources.value("/guide.json").body' in main and
             'if (!loadContent(resources, !workspace.isEmpty()))' in main, "Проверка состава портала")
    need(set(types) == aliases - separate and
         sorted(extra) == sorted(["archive/Fig5.json","archive/Iris2022.json", *separate]),
         "Маршруты встроенных ресурсов")
    for route, mime in types.items():
        need(mime == {".json":"application/json",".js":"text/javascript",".css":"text/css",
                      ".html":"text/html"}.get(Path(route).suffix), "Тип ресурса")
    menu = Menu(files["web/index.html"])
    targets = {"#iris2022","#fig5"} | ({"#research"} if complete else set())
    need(menu.options == {t:1 for t in targets} and all(menu.ids[t[1:]] == 1 for t in targets),
         "Выбор публикаций")
    router = files["web/portal.js"]
    need(all(k in router for k in ("'components/'","'components?'","'iris2022'","'fig5'")),
         "Маршруты существующих разделов")
    if not complete:
        need(not any("research" in files[k] for k in ("web/portal.js","web/index.html")),
             "Частично подключённый каталог")
        return
    need(menu.ids["researchBody"] == menu.ids["researchTitle"] == 1 and
         all(k in router for k in ("hash==='research'","hash.startsWith('research/')",
             "import('./research.js')","loadStyle('/research.css')","if(name==='research')")) and
         re.search(r"const paper=\[[^\]]*'research'[^\]]*\]\.includes\(name\)",router), "Навигация разборов")
    reader = files["web/research.js"]
    need(all(token in reader for token in ("'#research/'+id","book.statusLabels[x.status]",
         "x.conditions","x.observation","x.interpretation","x.limit","x.variants","w.sourceUrl",
         "x.citedOnPage","x.listedInIndex","w.limits","w.experiments","if(x.lesson)")),
         "Нет существенного поля карточки")
    need(re.findall(r"\bfetch\(([^)]*)\)",reader) == ["'/ScienceCatalog.json'", "'/ScienceDecisions.json'"] and "/api/" not in reader,
         "Постороннее действие в режиме чтения")


def baseline(root):
    docs = root/"Docs/ResearchPortal"
    plan = read(docs/"plan.json")
    checks = {q["id"]:q for s in plan["stages"] for q in s["checks"]}
    def approved(code,file):
        row = checks[code]
        target = docs/file
        need(row["status"] == "passed" and row["evidence"]["file"] == file and
             digest(target.read_bytes()) == row["evidence"]["sha256"], "Не совпала редакция проверки")
        return read(target)

    control = approved("02.03","StudyChecks.json")
    snapshot = approved("02.02","InventoryChecks.json")
    for name in ("Bibliography.json","Studies.json","PilotData.json"):
        need(digest((docs/name).read_bytes()) == control["attachments"][name], "Не совпала редакция реестра")
    works, studies = read(docs/"Bibliography.json"), read(docs/"Studies.json")
    need(works["publishable"] is False and studies["publishable"] is False and studies["reserved"] is True,
         "Внутренние материалы требуют отдельного решения")
    refs = unique((r["reference"],r) for r in works["records"])
    active = {i:r for i,r in refs.items() if r["catalog"]}
    need(set(refs) == set(range(1,43)) and set(active) == PUBLIC and
         all(r["matched_by"] is None and not r["related_articles"] for i,r in refs.items() if i not in active),
         "Неутверждённое включение работы")
    links = {(i,p) for i,r in active.items() for p in r["related_articles"]}
    need(control["web"] == works["totals"] == snapshot["web"] == dict(
         references=len(refs), linked_catalogs=len(active), with_research_links=len({i for i,p in links}),
         research_links=len(links)), "Обратные ссылки указателя")
    items = studies["studies"]
    files = {path for s in items for path in [s["method"],*s["data"]]}
    need(len(items) == control["studies"] == len({s["id"] for s in items}) and
         len(files) == control["sources"] and all(s["question"].strip() for s in items),
         "Неполный внутренний перечень вопросов")
    for code,report in (("08.03","Fig5PilotChecks.json"),("09.03","IrisPilotChecks.json")):
        need(approved(code,report)["status"] == "passed", "Статус проверки практикума")
    totals = dict(registered=len(refs), withCatalog=len(active), noCatalog=len(refs)-len(active),
                  matched=Counter(r["matched_by"] for r in active.values()), indexLinks=len(links),
                  indexWorks=len({i for i,p in links}), internalQuestions=len(items),
                  questionKinds=Counter(s["kind"] for s in items), internalFiles=len(files),
                  questionsWithWork=sum(bool(s["article_context"]) for s in items),
                  questionsWithTopic=sum(bool(s["catalog_topic"]) for s in items),
                  excludedProjects=snapshot["features"]["reserved_projects"],
                  excludedClasses=snapshot["features"]["reserved_classes"])
    return active, links, totals, items, snapshot["snapshot"]



def graph(root, active, snapshot):
    import inventory
    pubs, topics, models, projects, paths, current = {},set(),set(),{},set(),set()
    qt = (root/"Rdk/GUI/Qt/ExperimentCatalog/ExperimentCatalog.cpp").read_text(encoding="utf-8-sig")
    need(all(x in qt for x in ('mode==Papers?"publications":"articles"', 'refs.contains(tid)',
              'strings(topic["models"])', "c.variant->addItem(label,key)", "isSeriesVariant(config)",
              "launcher->launch(entry,selectedTopic")), "Проверьте штатные пути каталога Qt")
    for section,(file,dirname,_) in inventory.CATALOGS.items():
        data = read(root/"Bin"/file)
        for work in data["publications"]:
            key = section+":publication:"+work["id"]
            need(key not in pubs, "Повтор работы")
            need(work["title"].strip() and work["citation"].strip(), "Описание в каталоге Qt")
            inventory.web_link(work["url"])
            pubs[key] = work["url"]
            paths.update((key,section+":topic:"+t) for t in work["experiments"])
        for article in data["articles"]:
            topic = section+":topic:"+article["id"]
            need(topic not in topics and article["task"].strip() and article["models"], "Пустая или повторная тема")
            if article.get("url"):
                inventory.web_link(article["url"])
            topics.add(topic)
            models.update((topic,section+":variant:"+m) for m in article["models"])
        for project in data["projects"]:
            variant = section+":variant:"+project["name"]
            rel = (Path("Bin")/dirname/project["path"]).as_posix()
            need(variant not in projects and (root/rel).is_file()
                 and (root/rel).resolve().is_relative_to((root/"Bin"/dirname).resolve()),
                 "Отсутствует проект или путь вне каталога")
            need(project["title"].strip() and project["variant"].strip(), "Описание варианта")
            projects[variant] = rel
            if section == "neuron" and project["kind"] == "current":
                current.add(variant)
            need({(section+":topic:"+t,variant) for t in project["topics"]} ==
                 {(t,v) for t,v in models if v==variant}, "Тема и вариант не согласованы")
    linked = {r["catalog"] for r in active.values()}
    need(linked == pubs.keys() and len(linked) == len(active) and len(topics) == snapshot["topics"]
         and len(projects) == snapshot["variants"] and len(set(projects.values())) == snapshot["projects"],
         "Реестр и каталоги разошлись")
    need({t for w,t in paths} <= topics and {v for t,v in models} <= projects.keys(),
         "Связь указывает на отсутствующую запись")
    triples = {(w,t,v) for w,t in paths for topic,v in models if topic == t}
    need(len(triples) == 221 and len(paths) == 35 and len(models) == 328, "Состав исходных связей")
    return dict(urls=pubs, topics=topics, variants=projects, models=models, paths=paths, triples=triples, current=current)


def compare(book, active, links, origin):
    import inventory
    need(book["scope"] == "published" and type(book["newCalculations"]) is int and
         book["newCalculations"] == 0 and book["statusLabels"].keys() == STATUS.keys(),
         "Присвоен неподтверждённый результат")
    works = unique((w["ref"],w) for w in book["works"])
    need(works.keys() == active.keys(), "Неверная граница публикаций")
    cards, paths, tagged, outbound, inbound, lessons, rows = {},set(),set(),set(),set(),{},[]
    for number,w in sorted(works.items()):
        k, ref = w["id"], active[number]
        need(k == ref["catalog"] and w["identifiedBy"] == ref["matched_by"]
             and w["bibliography"].endswith("#ref"+str(number)), "Переназначение работы")
        if w["doi"]:
            need(w["sourceUrl"] == "https://doi.org/"+w["doi"], "Чужой DOI")
        need(bool(w["sourceUrl"]) == (number != 23), "Ссылка на источник")
        ids = []
        for x in w["experiments"]:
            ident, topic, page = x["id"], x["topic"], x["page"]
            need(ident not in cards and re.fullmatch(fr"{number:02d}\.[0-9]{{2}}",ident)
                 and x["status"] in STATUS, "Неверный код или статус")
            ids.append(ident)
            cards[ident] = x
            need(inventory.web_link(x["url"]) == "site:"+str(page), "Страница сайта")
            need(x["listedInIndex"] is ((number,page) in links) and
                 x["registered"] is ((k,topic) in origin["paths"]), "Обратная связь")
            if x["listedInIndex"]:
                outbound.add((number,page))
            if x["citedOnPage"]:
                inbound.add((number,page))
            if "lesson" in x:
                lessons[ident] = x["lesson"]
            for variant in x["variants"]:
                path = (k,topic,variant)
                need(path not in paths and (topic,variant) in origin["models"],
                     "Повтор или пропуск связи с вариантом")
                paths.add(path)
                if x["registered"]:
                    tagged.add(path)
        # Only approved numeric references and route fragments leave the verifier.
        rows.append(dict(ref=number, by=ref["matched_by"], externalSource=bool(w["sourceUrl"]),
                         sameExternalAddress=origin["urls"][k] == w["sourceUrl"],
                         registeredTopics=len({t for a,t in origin["paths"] if a == k}),
                         variants=len({v for a,t,v in paths if a == k}),
                         tasks=[dict(route="#research/"+i, status=cards[i]["status"],
                                     catalog=cards[i]["registered"]) for i in ids]))
    statuses = Counter(x["status"] for x in cards.values())
    need(tagged == origin["triples"] and len(paths) == 412 and len(cards) == 49, "Полнота путей")
    need(lessons == PRACTICE and statuses == STATUS, "Практикум или статус")
    need(outbound == links and inbound == links|{(8,111),(28,107)}, "Прямая и обратная ссылки")
    used = {v for _,_,v in paths}
    missing = origin["variants"].keys()-used
    detached = missing-{v for t,v in origin["models"]}
    all_topics = {topic for _,topic,_ in paths}
    need(missing == origin["current"] and len(detached) == 37 and
         origin["topics"]-all_topics == {"neuron:topic:110"} and
         missing-detached == {"neuron:variant:CableNeuronMulti","neuron:variant:CableNeuronMulti_Lengths"},
         "Нужна новая классификация пробелов")
    return dict(works=rows, scienceTasks=len(cards), statuses=statuses, practice=lessons,
                catalogTasks=sum(x["registered"] for x in cards.values()), topicCount=len(all_topics),
                topicVariantPairs=len({(t,v) for w,t,v in paths}), distinctVariants=len(used),
                distinctProjects=len({origin["variants"][v] for v in used}), registeredPaths=len(tagged),
                supplementalPaths=len(paths-tagged), workTopicPairs=len({(w,t) for w,t,v in paths}),
                oneWay=sum(x["listedInIndex"] != x["citedOnPage"] for x in cards.values()),
                unresolved=[k for k,x in cards.items() if x["status"] == "disputed"],
                noTopic=len(detached), outsideCases=len(missing-detached))


def local_corroboration(folder, book, origin, active, items):
    """External files are optional and read only. Do not follow document or site paths."""
    mapping = folder/"inventory01/Map11.json"
    sources = folder/"sourcecheck01/Sources11.json"
    need(digest(sources.read_bytes()) == "a2931a714fb390eadab7733005de154f9ea0d14ac6d78eafe0844ebc626c3188",
         "Новая редакция разбора источников")
    verified = read(sources)
    need(verified["publishable"] is False and verified["accepted"] is False and
         verified["baseMapSha256"] == digest(mapping.read_bytes()), "Редакция внешней карты")
    cross = read(mapping)
    need(cross["publishable"] is False and cross["newCalculations"] == verified["newCalculations"] == 0,
         "Права и происхождение")
    refs = unique((w["ref"],w) for w in verified["sources"])
    need(refs.keys() == active.keys() and len(cross["references"]) == 42 and
         {k:v["project"] for k,v in cross["variants"].items()} == origin["variants"],
         "Состав рабочих проектов")
    observed = 0
    for work in book["works"]:
        i = work["ref"]
        item, index = refs[i],cross["references"][str(i)]
        need(all(item[a] == work[b] for a,b in (
            ("catalog","id"),("title","title"),("doi","doi"),("year","year"),("identifiedBy","identifiedBy"),
            ("marks","locators"),("editionPagesOrArticle","pagesOrArticle"),("firstFilePages","sheets"))),
            "Работа, редакция или маркеры")
        need(origin["urls"][work["id"]] == index["catalogLink"], "Адрес в каталоге Qt")
        need(len(item["relations"]) == len(work["experiments"]), "Число связей")
        for task,relation in zip(work["experiments"],item["relations"]):
            need(task["citedOnPage"] is (task["page"] in index["citedBy"]) and
                 task["listedInIndex"] is (task["page"] in index["related"]) and
                 all(task[a] == relation[b] for a,b in (("topic","topic"),("page","site"),
                    ("registered","registered"),("markers","markers"),("relation","link"),("variants","variants"))),
                 "Сайт, иллюстрация или состав вариантов")
            observed += 1
    studies = cross["studies"]
    need(len(items) == len(studies) and all((s["article_context"],s["catalog_topic"]) ==
         (studies[s["id"]]["articleContext"],studies[s["id"]]["catalogTopic"]) for s in items),
         "Контекст вопроса")
    return dict(works=len(refs), relations=observed, locations=sum(len(r["marks"]) for r in refs.values()),
                questions=Counter(s["evidence"] for s in studies.values()),
                directlyLinkedQuestions=sum(bool(s["explicitSiteLinks"]) for s in studies.values()))



def audit(root, files=None, *, source_folder=None, allow_pilots=False):
    """Report only after all invariants pass. Raw internal data never enters the return value."""
    import inventory
    if files is None:
        files = ui_files(root)
    complete = EDITION.keys() <= files.keys()
    need(complete or allow_pilots and not EDITION.keys() & files.keys(), "Не все ресурсы каталога подключены")
    resources(files, complete)
    active, links, totals, items, snapshot = baseline(root)
    origin = graph(root, active, snapshot)
    report = dict(scope="static", accepted=False, newCalculations=0, baseline=totals,
                  catalog=dict(works=len(origin["urls"]), topics=len(origin["topics"]), variants=len(origin["variants"]),
                               workTopicPairs=len(origin["paths"]), topicVariantPairs=len(origin["models"]),
                               workTopicVariants=len(origin["triples"])),
                  pilotRoutes=list(PRACTICE.values()), science=None, crossCheck=None)
    if not complete:
        return report
    book = json.loads(files["web/ScienceCatalog.json"],object_pairs_hook=unique)
    results = compare(book,active,links,origin)
    for k,h in EDITION.items():
        inventory.check_content(files[k])
        need(digest(files[k].encode()) == h, "Проверьте редакцию и открытый состав материалов")
    questions = {t["question"] for w in book["works"] for t in w["experiments"]}
    need(len(questions) == 49, "Повтор вопроса")
    results["exactInternalQuestionMatches"] = sum(s["question"] in questions for s in items)
    covered = {t["topic"] for w in book["works"] for t in w["experiments"]}
    results["internalQuestionsByTopic"] = sum(q["catalog_topic"] in covered for q in items)
    results["internalQuestionsByWork"] = sum(q["article_context"] in origin["urls"] for q in items)
    # A standalone topic has no publication edge and is deliberately absent from works.
    reader = files["web/research.js"]
    require_route = ("hash==='research/topic-110'", "link(route('topic-110')", "CableNeuronMulti_Lengths",
                     "const cable110=", "cable110Page();return;")
    need(all(k in reader for k in require_route), "Самостоятельная тема 110")
    extra = {v for topic,v in origin["models"] if topic=="neuron:topic:110"}
    combined = extra | {v for w in book["works"] for t in w["experiments"] for v in t["variants"]}
    report["standalone"] = dict(route="#research/topic-110", publication=None, variants=len(extra),
                                relatedQuestions=sum(q["catalog_topic"]=="neuron:topic:110" for q in items))
    report["combined"] = dict(topics=len(covered | {"neuron:topic:110"}), variants=len(combined),
                              projects=len({origin["variants"][v] for v in combined}),
                              unlinkedVariants=len(origin["variants"])-len(combined))
    report["science"] = results
    if source_folder is not None:
        report["crossCheck"] = local_corroboration(source_folder,book,origin,active,items)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--local-index",type=Path,help="Необязательно, локальные указатели редакционной сверки")
    parser.add_argument("--allow-pilots",action="store_true",help="Допустить исходное состояние только с двумя практикумами")
    args = parser.parse_args()
    if any(str(p).startswith(("//","\\\\")) for p in (args.local_index,args.root) if p):
        parser.error("Нужны локальные папки")
    sys.path.insert(0,str(args.root/"Scripts/ResearchPortal"))
    try:
        result = audit(args.root,source_folder=args.local_index,allow_pilots=args.allow_pilots)
    except (ValueError, KeyError, TypeError, OSError, ET.ParseError, AttributeError, IndexError):
        print("Проверка состава, связей или доступа к материалам не пройдена.",file=sys.stderr)
        return 1
    sys.stdout.buffer.write((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    return 0


if __name__ == "__main__":
    sys.exit(main())
