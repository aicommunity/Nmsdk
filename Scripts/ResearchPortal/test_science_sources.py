"""Static provenance controls for the science exercises. Requires no journal files."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

from test_science_catalog import catalogs, digest, encode, read, require

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT/"Docs/ResearchPortal/ScienceSources.json"
CATALOG = ROOT/"App/ResearchPortal/web/ScienceCatalog.json"
APPROVED = "2c7dd00c5ec946675b9feb7979cdadf318484175400e0e87c051f75ae305cd7c"
NEURON = "Docs/Audit/Neuron-Models-Comparison/"
RESULTS = NEURON+"Results/"
CLASSIC = "Reports/StructTrainClassic/"
PAPERS = "Docs/ResearchPortal/"
DATA = "Reports/StructuralTraining/"
# Only project-relative sources already used for the open assignments.
REPORTS = {
    2: [RESULTS+"N01/Comparison.csv", RESULTS+"N01-Nonlinear/Comparison.csv"],
    3: [RESULTS+"N05-Saved/"+f for f in ("Events.csv","Historical-Control.csv")],
    5: [RESULTS+"N02-dendrites/Comparison.csv", RESULTS+"N02-frequency/Network-Counters.csv",
        "Docs/GUI/NeuronLab/Measurements.ru.md"],
    8: [RESULTS+"2015/"+f for f in ("Archive-RU.md","Figure7-RU.md","Motor-Timing-RU.md")],
    15: ["Docs/GUI/ExperimentCatalog/Catalog.ru.md"],
    23: [CLASSIC+"IrisColdPanel/measurements.csv","Reports/StructTrainAutoPreset/SynapseComparison/pairs.csv"],
    28: [PAPERS+"Fig5PilotChecks.json",PAPERS+"Fig5Method.md"],
    29: [DATA+f for f in ("MC.ru.md","summary.csv","calibration.csv")],
    30: [PAPERS+"IrisSourcesChecks.json",PAPERS+"IrisPilotChecks.json",
         CLASSIC+"EremenkoTraining/summary.csv",CLASSIC+"EremenkoReproduction/objects.csv"],
    31: ["Docs/GUI/ExperimentCatalog/Results/training.csv",CLASSIC+"IrisColdPanel/measurements.csv"],
    34: ["Docs/GUI/ExperimentCatalog/Results/epochs.csv",CLASSIC+"EremenkoTraining/structures.csv"],
    41: [RESULTS+"N03-Source/"+f for f in ("README-RU.md","Origin.csv","Pixels.csv","Comparison.csv")]
}
FIELDS = ("id","topic","page","registered","relation","status","variants","markers","conditions","evidence")


def seal(value):
    return digest(encode(value).encode())


def signed_reports(root):
    return {f:digest((root/f).read_bytes().replace(b"\r\n",b"\n")) for lst in REPORTS.values() for f in lst}


def witnesses(root):
    # The full decoded NPZ/DAT comparison belongs to science_archive.py.
    data,refs,_,_ = catalogs(root)
    signals = {}
    for key, entry in data.items():
        if not key.startswith("neuron:variant:") or entry["kind"] != "archive":
            continue
        name = entry["name"]
        require(re.fullmatch(r"[A-Za-z0-9_-]+",name), "Archive name")
        meta = read(root/"Bin/Configs/NeuronLab/References"/(name+".json"))
        raw = root/NEURON/"Reference-Neuron/Signals"/(name+".npz")
        families = {p["publication"] for p in entry["pairs"]}
        require(len(families) == 1 and meta["sha"] == digest(raw.read_bytes()), "Signal origin")
        signals[name] = [families.pop(),meta["sha"],entry["control_sha256"]]
    require(len(signals)==29,"Distinct archives")
    return dict(data=data, refs=refs, signals=signals, reports=signed_reports(root),
                index=read(root/PAPERS/"Bibliography.json")["bibliography_html_sha256"],
                iris=read(root/PAPERS/"IrisSourcesChecks.json")["sourceCheck"]["publication"])


def prove(proof, book, evidence):
    require(proof["scope"] == book["scope"] == "published" and
            type(book["newCalculations"]) is int and proof["newCalculations"] == book["newCalculations"] == 0, "Invalid scope")
    require(proof["siteIndexSha256"] == evidence["index"], "Index revision")
    articles = {w["ref"]:w for w in book["works"]}
    require(len(proof["works"]) == len(book["works"]) == len(REPORTS) and
            set(REPORTS) == articles.keys() == {w["ref"] for w in proof["works"]}, "Edition boundary")
    terms, web, signals, foreign = set(),set(),set(),set()
    for entry in proof["works"]:
        i = entry["ref"]
        w = articles[i]
        ref = evidence["refs"][i]
        require(w["id"] == ref["catalog"] and entry["qt"] == evidence["data"][w["id"]]["url"]
                and all(entry[k] == w[j] for k,j in (("edition","pageBasis"),("article","pagesOrArticle"),
                        ("leaves","sheets"),("publication","sourceUrl"),("year","year"))), "Work identity")
        require(re.fullmatch("[0-9a-f]{64}",entry["primarySha256"]), "Edition SHA")
        # Leaf numbers, printed pages and leaves of an entire issue are separate namespaces.
        leaves, markers = {},set()
        for loc in w["locators"]:
            leaf = str(loc["filePage"])
            ids = [f"F{v}" for v in loc["figures"]]+[f"T{v or 0}" for v in loc["tables"]]
            require(leaf not in leaves and 1 <= int(leaf) <= entry["leaves"] and not markers.intersection(ids),
                    "Ambiguous locator")
            leaves[leaf] = dict(markers=ids)
            for k,field in (("printPage","print"),("volumeFilePage","issueLeaf")):
                if k in loc:
                    leaves[leaf][field] = loc[k]
            markers.update(["P"+leaf,*ids])
        require(entry["pages"] == leaves, "Wrong page or illustration")
        if i == 30:
            iris = evidence["iris"]
            require((entry["primarySha256"],w["doi"]) == (iris["sha256"],iris["doi"]) and
                    "T"+str(iris["table"]) in leaves[str(iris["page"])]["markers"], "Iris publication")
        reports = sorted((name,evidence["reports"][name]) for name in REPORTS[i])
        require(seal(reports) == entry["reportsSha256"], "Changed source report")
        cards, npz = {},{}
        for task in w["experiments"]:
            code, num = task["id"],task["page"]
            require(code not in terms and set(task["markers"]) <= markers, "Unknown marker")
            terms.add(code)
            web.add(str(num))
            need = proof["site"][str(num)]["cites"]
            require(task["citedOnPage"] is (i in need) and task["listedInIndex"] is (num in ref["related_articles"]),
                    "Site and bibliography links")
            cards[code] = [num,*task["markers"]]
            for tag in task["variants"]:
                if tag.startswith("neuron:variant:"):
                    key = tag.split(":")[-1]
                    npz[key] = evidence["signals"][key]
                    if npz[key][0] != w["id"].split(":")[-1]:
                        foreign.add(code)
                    signals.add(key)
        require(entry["assignments"] == cards, "Card to page mapping")
        require(entry.get("signalPairsSha256") == (seal(npz) if npz else None), "Archive linkage")
        fields = [[case[k] for k in FIELDS] for case in w["experiments"]]
        require(seal(fields) == entry["assignmentsSha256"], "Changed conditions, scope or status")
    require(len(terms)==49 and len(web)==27 and web==proof["site"].keys() and signals==evidence["signals"].keys(),
            "Insufficient coverage")
    require(foreign == {"02.02","03.01","03.02","08.01","08.04","15.02"}, "Cross-publication comparisons")
    require(seal(proof)==APPROVED, "Review the evidence register before changing the approved digest")
    return dict(works=len(articles), assignments=len(terms), signalArchives=len(signals),
                archiveExceptions=sorted(foreign), sitePages=len(web), reports=len(evidence["reports"]),
                locators=sum(len(w["pages"]) for w in proof["works"]),
                otherQtAddresses=[w["ref"] for w in proof["works"] if w["qt"]!=w["publication"]],
                newCalculations=0, review="metadata")


def checked_copy(directory, item, expected):
    """Only compare an indexed publication to its reviewed entry. Keep names out of the report."""
    name = item["file"]
    require(isinstance(name, str) and name and "\\" not in name and ":" not in name
            and not name.startswith("/") and not set(name.split("/")) & {"", ".", ".."}, "Local edition")
    require(item["sha256"] == expected, "Editorial digest")
    base = directory.resolve(strict=True)
    file = (base/name).resolve(strict=True)
    require(file.is_relative_to(base) and file.is_file(), "Local edition")
    require(digest(file.read_bytes()) == expected, "Different primary edition")


def local_check(root, proof, book, *, papers=None, site=None, copies=None):
    """Use optional editor-only metadata, published page bodies and, on request, original file digests."""
    require(copies is None or papers is not None, "Editorial index required")
    outcome = prove(proof,book,witnesses(root))
    if papers is not None:
        source = read(papers)
        works = {w["ref"]:w for w in source["sources"]}
        require(len(works) == len(source["sources"]) == 12, "Editor source index")
        for entry in proof["works"]:
            data = works[entry["ref"]]
            require(entry["primarySha256"] == data["sources"][0]["sha256"] and
                    entry["reportsSha256"] == seal(sorted(data["evidence"].items())), "Editorial evidence")
            if entry["ref"]==28:
                require(entry["issueSha256"]==data["sources"][1]["sha256"], "Whole issue")
            if copies is not None:
                checked_copy(copies, data["sources"][0], entry["primarySha256"])
                if entry["ref"] == 28:
                    checked_copy(copies, data["sources"][1], entry["issueSha256"])
        outcome["indexedEditions"] = len(works)
        if copies is not None:
            outcome.update(primaryCopies=len(works), completeIssues=1)
    if site is not None:
        file = site/"build/articles.json"
        log = read(site/"review/published.json")
        require(log["approved"]["ed28kit/articles.json"] == digest(file.read_bytes()), "Site edition")
        articles = read(file)
        expected = {page:s["bodySha256"] for page,s in proof["site"].items()}
        expected["44"] = proof["siteIndexSha256"]
        require(all(int(i) in log["updated"] and digest(articles[i]["introtext"].encode())==sha
                    for i,sha in expected.items()), "Published page body")
        outcome["publishedBodies"] = len(expected)
    return outcome


class ScienceSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = read(MANIFEST)
        cls.book = read(CATALOG)
        cls.evidence = witnesses(ROOT)

    def test_published(self):
        report = prove(self.proof,self.book,self.evidence)
        self.assertEqual(report["otherQtAddresses"],[2,3,5,23,41])
        self.assertEqual(report["locators"],43)
        self.assertEqual(report["reports"],29)

    def test_primary_copy(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as temp:
            path = Path(temp)
            payload = b"sample edition"
            original = {"file":"article.pdf", "sha256":digest(payload)}
            file = path/original["file"]
            file.write_bytes(payload)
            checked_copy(path, original, original["sha256"])
            for name in ("../article.pdf", "/article.pdf", "drive:article.pdf"):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    checked_copy(path, dict(original, file=name), original["sha256"])
            file.write_bytes(payload+b" revision")
            with self.assertRaisesRegex(ValueError, "Different primary edition"):
                checked_copy(path, original, original["sha256"])
            with self.assertRaisesRegex(ValueError, "Editorial digest"):
                checked_copy(path, dict(original, sha256=digest(file.read_bytes())), original["sha256"])

    def test_origins(self):
        for number, mutate in enumerate((
            lambda p,w:w["pages"]["8"].update(print=56),
            lambda p,w:w["pages"]["8"].update(issueLeaf=306),
            lambda p,w:w["pages"]["7"].update(markers=["T1"]),
            lambda p,w:w.update(primarySha256="0"*64),
            lambda p,w:w.update(signalPairsSha256="0"*64),
            lambda p,w:w.update(qt="https://example.invalid/"),
            lambda p,w:p["site"]["107"].update(cites=[]),
            lambda p,w:p["site"]["72"].update(bodySha256="0"*64),
            lambda p,w:p.update(newCalculations=1),
            lambda p,w:w.update(unreviewed="extra material"),
        ),1):
            proof = deepcopy(self.proof)
            mutate(proof,next(t for t in proof["works"] if t["ref"]==28))
            with self.subTest(case=number),self.assertRaises(ValueError):
                prove(proof,self.book,self.evidence)

    def test_task(self):
        for number,mutate in enumerate((
            lambda t:t.update(markers=["F6"]),
            lambda t:t.update(status="reproduced"),
            lambda t:t.update(conditions="Другая частота"),
            lambda t:t.update(variants=["neuron:variant:Fig6_S1"]),
            lambda t:t.update(evidence=[]),
            lambda t:t.update(listedInIndex=False),
        ),1):
            book = deepcopy(self.book)
            card = next(t for w in book["works"] for t in w["experiments"] if t["id"]=="28.01")
            mutate(card)
            with self.subTest(case=number),self.assertRaises(ValueError):
                prove(self.proof,book,self.evidence)

    def test_report_and_archive(self):
        missing = dict(self.evidence,reports={**self.evidence["reports"],REPORTS[28][0]:"0"*64})
        with self.assertRaisesRegex(ValueError,"source report"):
            prove(self.proof,self.book,missing)
        for column in (0,1,2):
            changed = dict(self.evidence,signals=deepcopy(self.evidence["signals"]))
            changed["signals"]["Fig5"][column] = "0"*64
            with self.subTest(column=column),self.assertRaisesRegex(ValueError,"Archive linkage"):
                prove(self.proof,self.book,changed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources",type=Path,help="Локальный проверенный редакционный указатель")
    parser.add_argument("--site",type=Path,help="Локальная сборка опубликованных страниц")
    parser.add_argument("--copies", type=Path, help="Каталог сверенных изданий, требуется --sources")
    args = parser.parse_args()
    if args.copies and not args.sources:
        parser.error("--copies требует --sources")
    if any(str(arg).startswith(("//","\\\\")) for arg in (args.sources,args.site,args.copies) if arg):
        parser.error("Нужны локальные данные")
    try:
        result = local_check(ROOT,read(MANIFEST),read(CATALOG),papers=args.sources,site=args.site,copies=args.copies)
    except (OSError,ValueError,TypeError,KeyError,IndexError):
        print("Не пройдена сверка метаданных или источников.",file=sys.stderr)
        return 1
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0


if __name__=="__main__":
    if any(a.split("=")[0] in ("--sources", "--site", "--copies") for a in sys.argv[1:]):
        sys.exit(main())
    unittest.main()
