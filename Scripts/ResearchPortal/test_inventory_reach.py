"""Static routes from the two Qt catalogues and Designer to stage 02 descriptions.

An internal report. No process launches, Git, automatic publication or locale fallback.
Run python -B Scripts/ResearchPortal/test_inventory_reach.py [--report NEW.json].
"""
from collections import Counter
import csv
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
REPORT = VIEWER = None
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--viewer", type=Path)
    args = parser.parse_args()
    VIEWER = args.viewer
    ROOT, REPORT = args.root.resolve(), args.report
    sys.path.insert(0, str(ROOT/"Scripts/ResearchPortal"))

from inventory import CATALOGS, catalog, check_content, json_object, require

BIN = ROOT/"Bin"
QT = ROOT/"Rdk/GUI/Qt"
LAB = ROOT/"Libraries/Nmsdk-PulseLib/GUI/Qt"
DOC = ROOT/"Docs/ResearchPortal"
SCOPES = {"candidate", "diagnosis", "inference", "templates", "manual-review"}


def read(path):
    return path.read_text(encoding="utf-8-sig")


def doc(path):
    return json.loads(read(path), object_pairs_hook=json_object)


def verify_entries(data):
    for group, fields in [("publications", ("abstract","citation")),
                          ("articles", ("text","task")), ("projects", ("variant",))]:
        for entry in data[group]:
            require(all(entry.get(f,"").strip() for f in fields), "Empty catalogue field in "+group)
    for v in data["projects"]:
        if not v["topics"]:
            require(v.get("suggestion","").strip() and 0 <= v["group"] < len(data["sections"]),
                    "No route for an ungrouped variant")
        require(set(v.get("topicOnly",[])) <= set(v["topics"]) and
                not (v.get("variantOnly") and v.get("topicOnly")), "Both paragraphs hidden")


class PageLinks(HTMLParser):
    """Navigation only. The Russian content filter is not an English-language classifier."""
    def __init__(self, text):
        super().__init__()
        self.anchors, self.links = [], []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "a":
            if "name" in fields:
                self.anchors.append(fields["name"])
            if "href" in fields:
                self.links.append(fields["href"])


def reachable(pages):
    visited, pending = set(), ["index.html"]
    while pending:
        page = pending.pop()
        if page not in visited:
            require(page in pages, "Missing manual page "+page)
            visited.add(page)
            pending.extend(p.split("#",1)[0] for p in pages[page].links if p.split("#",1)[0].endswith(".html"))
    require(visited == set(pages), "Orphan manual page")
    return visited


def audit():
    snapshot = doc(DOC/"InventoryChecks.json")
    expected = snapshot["snapshot"]
    features = snapshot["features"]
    names = {p.relative_to(BIN).as_posix() for p in (BIN/"Configs").rglob("*") if p.is_file()}
    routes, variants, counts = {}, {}, Counter()
    for key,(source, prefix, _) in CATALOGS.items():
        raw = read(BIN/source)
        result = catalog(key, raw, names)
        entries = json.loads(raw, object_pairs_hook=json_object)
        verify_entries(entries)
        for group in ("publications", "topics", "variants", "topics_without_publication", "variants_without_topic"):
            counts[group] += len(result[group])
        for item in result["variants"]:
            path = item["project"]
            description = (Path(path).parent/"README.md").as_posix()
            require(description in names, "Catalogue README missing or case mismatch")
            variants[item["id"]] = path
            routes[path] = "catalog"
    require(all(expected[k] == counts[k] for k in ("publications","topics","variants","topics_without_publication",
                                                   "variants_without_topic")), "Catalogue scope changed")
    require(len(routes) == expected["projects"], "Shared projects changed")
    rows = list(csv.DictReader(read(DOC.parent/"GUI/ExperimentCatalog/Inventory.csv").splitlines()))
    require(Counter(r["scope"] for r in rows) == features["scopes"], "Review configuration scopes")
    settings, pages_to_read = {}, []
    for line,row in enumerate(rows,2):
        if row["scope"] not in SCOPES:
            continue
        require(row["readme"] == "1", "Missing README in inventory")
        path = "Configs/"+row["configuration"]
        require(path in names and path not in settings, "Inventory row "+str(line))
        settings[path] = line
        routes.setdefault(path, "designer")
    require(len(rows) == features["projects"] and
            len(settings) == len(rows)-features["reserved_projects"], "Eligibility changed")
    for path in routes:
        folder = Path(path).parent
        target = (folder/"README.md").as_posix()
        require(target in names, "Missing UTF-8 README for "+path)
        body = read(BIN/target)
        require(body.strip() and "\ufffd" not in body and "\0" not in body, "Unreadable description")
        check_content(body)
        title = body.splitlines()[0].removeprefix("# ") if settings.get(path) in (310, 311, 924, 925) else ""
        pages_to_read.append(dict(path=str(BIN/target), title=title))
    require((len(routes), len(settings), list(routes.values()).count("designer")) == (951, 849, 613),
            "Review variant and inventory routes")
    if VIEWER:
        with tempfile.TemporaryDirectory(prefix="nm-manual-") as home:
            manifest = Path(home)/"pages.json"
            manifest.write_text(json.dumps(pages_to_read,ensure_ascii=False),encoding="utf-8")
            run = subprocess.run([VIEWER.resolve(), manifest], cwd=home, stdout=subprocess.PIPE,
                                 check=True, timeout=100, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            rendered = json.loads(run.stdout)
            require(rendered["read"] == len(routes) and rendered["titles"] == 4, "Incomplete Qt reader run")
            print(json.dumps(rendered))
    anchor = sorted([k, v] for k,v in variants.items()) + sorted([k,v] for k,v in settings.items())
    digest = sha256(json.dumps(anchor, ensure_ascii=False, separators=(",",":")).encode()).hexdigest()
    require(digest == "8b992578ad327b026a9ef48010ab15554030f37563a33536608a80962f9e453a",
            "Inspect changed project and variant identities "+digest)
    for path,marks in [
        (QT/"ExperimentCatalog/ExperimentCatalog.cpp",
         ['esc(paper,"abstract")','esc(topic,"text")','esc(config,"variant")',
          'esc(config,"suggestion")','esc(topic,"task")','c.readme->showMarkdown(source->descriptionPath(config))',
          "showAllVariants->isChecked()"]),
        (LAB/"NeuronLab/NeuronLabMainWindow.cpp", ['"/../SpikeSamples/NM-Neurons/"','+"/README.md"']),
        (LAB/"StructuralTraining/TrainingCatalog.cpp", ['root+"/"+entry["path"].toString()','+"/README.md"']),
        (QT/"UGEngineControlWidget.cpp", ["SLOT(actionProjectDescription())","designer.html#description"]),
        (QT/"UProjectDescriptionWindow.cpp", ['"README.md"', '"Description.rtf"', "loadMarkdownFromFile"])]:
        text = read(path)
        require(all(mark in text for mark in marks), "Inspect Qt entry points in "+path.name)
    guide = doc(ROOT/"App/ResearchPortal/web/guide.json")
    for language in ("ru", "en"):
        pages = {p.name: PageLinks(read(p)) for p in (BIN/"Help"/language).glob("*.html")}
        require({Path(p).stem for p in reachable(pages)} == set(guide["pages"]), "Manual integration")
        require("description" in pages["designer.html"].anchors, "Designer entry")
    return dict(scope="Qt Markdown reader" if VIEWER else "Static files and Qt source only", totals=dict(counts),
                configurations=len(settings), reserved=len(rows)-len(settings),
                inBoth=len(settings)-list(routes.values()).count("designer"),
                union=len(routes), readme=len(pages_to_read), identity=digest, manualPages=len(pages),
                variants=variants, configurationRows={str(v):[k,routes[k]] for k,v in settings.items()})


class InventoryReach(unittest.TestCase):
    def test_inventory(self):
        result = audit()
        if REPORT:
            with REPORT.open("x", encoding="utf-8") as file:
                json.dump(result,file,ensure_ascii=False,indent=2)
                file.write("\n")

    def test_reader_evidence(self):
        record = doc(DOC/"ProjectTextsEvidence.json")
        summary = record["summary"]
        self.assertEqual((record["scope"], record["coverage"], record["status"]), ("11.01", "partial", "passed"))
        self.assertEqual((record["changedRows"], record["incomplete"], record["preserved"]),
                         ([310, 311, 924, 925], [310], 22))
        self.assertEqual((summary["configurations"], summary["reserved"], summary["inBoth"],
                          summary["union"], summary["readme"]), (849, 92, 236, 951, 951))
        suite = record["regression"]
        self.assertEqual((len(set(suite["tests"])), suite["python"]), (9, 411))
        self.assertIn("ResearchPortal.Guide.ProjectTexts", suite["tests"])
        from test_manual_evidence import check_sha
        for key in ("readmeSha256", "readerSha256", "guideSha256"):
            check_sha(record[key])
        for key, qt in (("local", "5.15.2"), ("W08", "5.15.2"), ("W15", "5.15.2"),
                        ("L11", "5.15.3"), ("L12", "6.2.4")):
            item = record["hosts"][key]
            self.assertEqual((item["qt"], item["read"], item["titles"]), (qt, 951, 4))
            check_sha(item["exe"])
            if key != "local":
                for field in ("upload", "build", "manifest", "log"):
                    check_sha(item[field])
        check_sha(record["hosts"]["W08"]["isolated"])

    def test_orphan(self):
        with self.assertRaisesRegex(ValueError, "Orphan"):
            reachable({name: PageLinks("<h1>Test</h1>") for name in ("index.html","unused.html")})

    def test_missing_advice(self):
        data = {"projects":[{"variant":"V","topics":[],"suggestion":" "}],"articles":[],"publications":[]}
        with self.assertRaisesRegex(ValueError, "ungrouped"):
            verify_entries(data)
        data["projects"][0].update(topics=["X"],topicOnly=["X"],variantOnly=True)
        with self.assertRaisesRegex(ValueError,"hidden"):
            verify_entries(data)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])
