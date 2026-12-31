"""Check the 104 declarations on eight additional Qt forms against placement, handlers and help."""
from collections import Counter
import csv
import json
from pathlib import Path
import re
import unittest
from xml.etree import ElementTree as ET

import test_inspector_help as inspector
import test_tools_help as tools
from inventory import json_object, require

ROOT = Path(__file__).resolve().parents[2]
QT = ROOT / "Rdk/GUI/Qt"


def check_forms():
    with (ROOT/"Tests/Integration/GUI/AdditionalFormActions.csv").open(encoding="utf-8-sig", newline="") as stream:
        baseline = list(csv.DictReader(stream))
    keys = [(r["form"], r["key"]) for r in baseline]
    require(len(keys) == len(set(keys)) == 104, "duplicate, missing or new baseline name")
    expected = Counter({**tools.FORMS, inspector.EDITOR:4, inspector.LEGACY:36, inspector.MODERN:36})
    require(Counter(form for form, _ in keys)==expected, "unexpected form inventory")
    inspector_rows = {(r["owner"], r["key"]): r for r in inspector.collect()}
    rows = {}
    for form in expected:
        xml = ET.parse(QT/(form+".ui"))
        cpp = (QT/(form+".cpp")).read_text(encoding="utf-8-sig")
        code = tools.flat(cpp)
        for action in xml.iter("action"):
            key = action.get("name")
            require((form, key) not in rows, "Duplicate form action")
            ref = "ui->"+key
            label = action.findtext("property[@name='text']/string", "")
            ui_places = [w.get("name") for w in xml.iter("widget")
                         if w.find(f"addaction[@name='{key}']") is not None]
            cpp_places = [owner or "this" for owner in re.findall(r"(?:(\w+)->)?addAction\("+ref+r"\);",code)]
            places = sorted(set(ui_places+cpp_places))
            topics = [topic for topic, ids in tools.assignments(code) if ref in ids]
            connects = re.findall(r"connect\("+ref+r",SIGNAL\(triggered\((?:bool)?\)\),(\w+),SLOT\((\w+)\(\)\)\)",code)
            target = ["::".join((form if owner=="this" else owner, slot)) for owner,slot in connects]
            auto = "on_"+key+"_triggered"
            if "::"+auto+"(" in code:
                target.append(form+"::"+auto)
            flags = re.findall(re.escape(ref)+r"->set(?:Enabled|Visible)\(([^)]+)\)",code)
            if not places:
                status = "unplaced"
                require(not (topics or target or flags or ref in code or xml.findall(f".//connection[sender='{key}']")),
                        "undeclared route "+form+" "+key)
            else:
                status = "disabled" if flags==["false"] else "mapped"
                require(len(target)==len(topics)==1, form+" "+key+" needs one handler and one topic")
                require(all(action.findtext(f"property[@name='{f}']/bool")!="false" for f in ("enabled","visible")),
                        "changed form flag "+key)
                page, anchor = topics[0].split("#")
                for lang in ("ru", "en"):
                    html = (ROOT/"Bin/Help"/lang/page).read_text(encoding="utf-8-sig")
                    require(html.count(f'<a name="{anchor}"></a>')==1, "bad help target "+topics[0])
            if form in inspector.FORMS:
                row = inspector_rows[form, key]
                require((status,"".join(topics))==(row["status"],row["topic"]), "inspector disagreement "+key)
            rows[form,key] = dict(form=form, key=key, caption=label, status=status, installedOn=" / ".join(places),
                                  target="".join(target), topic="".join(topics), runtimeFlags=",".join(flags))
    require(rows.keys()==set(keys), "the eight forms have drifted from the recorded key set")
    total = Counter(r["status"] for r in rows.values())
    require(total==dict(mapped=62, disabled=2, unplaced=40), "count drift")

    require([rows[key] for key in keys] == baseline, "Review labels, placements, handlers and topics together")


class AdditionalForms(unittest.TestCase):
    def test_action_inventory(self):
        check_forms()


    def test_artifacts(self):
        data = json.loads((ROOT/"Docs/ResearchPortal/OtherToolsEvidence.json").read_bytes(),
                          object_pairs_hook=json_object)
        self.assertEqual((data["scope"], data["coverage"], data["status"]), ("11.01", "partial", "passed"))
        suite = data["regression"]
        self.assertEqual((len(set(suite["tests"])), suite["python"]), (37, 419))
        self.assertIn("ResearchPortal.Guide.OtherTools", suite["tests"])
        self.assertEqual(data["additional"]["byStatus"], {"mapped": 62, "disabled": 2, "unplaced": 40})
        self.assertEqual([x["id"] for x in data["trials"]], ["otg01", "otgpr01", "otgpr02"])
        from test_manual_evidence import check_sha
        for digest in [data["guideSha256"], data["testSha256"], suite["logSha256"], data["additional"]["sha256"],
                       *(x["logSha256"] for x in data["trials"])]:
            check_sha(digest)
        for key, qt in (("local", "5.15.2"), ("L11", "5.15.3"), ("L12", "6.2.4")):
            host = data["hosts"][key]
            check_sha(host["log"])
            check_sha(host["testExe"])
            if key != "local":
                check_sha(host["firstTimeout"])
                check_sha(host["reportsSha256"])
                self.assertEqual(host["inputs"], 494)
            for name in ("chromium", "firefox"):
                browser = host["browsers"][name]
                self.assertEqual((browser["guideSha256"], browser["status"], browser["pages"], browser["headings"]),
                                 (data["guideSha256"], "passed", 36, 395))
            case = host["other"]
            self.assertEqual(case["qt"], qt)
            self.assertIs(case["classFilesWritten"], False)
            self.assertIs(case["unchangedProjectDuringF1"], True)
            for language in ("ru", "en"):
                result = case[language]
                self.assertIs(result["favoritesReleased"], True)
                self.assertIs(result["unchangedLinks"], True)
                self.assertEqual((result["disabled"], result["modalEditors"], result["releasedManuals"]),
                                 (2, 5, 6))
                self.assertEqual(result["menus"], 4)
                self.assertIn(result["disabledHighlighted"], range(3))
                self.assertEqual(result["f1"], 58 + result["disabledHighlighted"])


if __name__ == "__main__":
    unittest.main()
