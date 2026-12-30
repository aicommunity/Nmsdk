"""Do not conflate an assigned name with a live F1 action or a course result."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import unittest

from inventory import json_object, require

DOC = Path(__file__).resolve().parents[2]/"Docs/ResearchPortal"
SECTIONS = ["application", "queue", "queue", "queue-control", "application", "application-control",
            "confirm", "confirm", "schedule", "confirm", "confirm", "application-result"]
SAMPLES = {"menu-application", "menu-queue", "queue-control", "confirm-start", "confirm-cancel",
           "result", "schedule"}


def check_sha(text):
    require(re.fullmatch(r"[a-f0-9]{64}", text), "Missing digest")


def verify_browser(record, browser, evidence):
    require(record["status"] == "passed" and record["browser"] == browser and
            record["guideSha256"] == evidence["guideSha256"], "Wrong guide version")
    require((record["pages"], record["headings"], record["keys"], record["links"]) == (34, 368, 34, 111),
            "Partial browser traversal")
    require(record["figures"] == {k: [v["width"], v["height"]] for k, v in evidence["figures"].items()},
            "Illustration not loaded")
    expected = {"/", "/archive/Fig5.json", "/guide.json", "/portal.css", "/portal.js", "/plot.js",
                "/guide.css", "/guide.js"}
    expected.update("/guide/"+name+".png" for name in record["figures"])
    require(record["requests"] == sorted(expected), "Unexpected network dependency")
    require(set(record["screens"]) == {"contents", "compact", "search", "console"}, "Missing captures")
    for item in record["screens"].values():
        check_sha(item)


def verify_dialog(record, lang, mapping):
    require(len(mapping) == 66 and record["mapping"] == mapping, "Qt name or topic mismatch")
    checks = record["checks"]
    require(checks[-1] == "PASS" and record["total"] == len(checks)+len(mapping) == 158, "Partial Qt run")
    require([s.removeprefix("F1 target ") for s in checks if s.startswith("F1 target ")] == SECTIONS,
            "Missing interactive help")
    anchors = [s for s in checks if " local topic #" in s]
    require(anchors == [lang+" local topic #"+a for a in SECTIONS[:9]] +
            [("en" if lang == "ru" else "ru")+" local topic #schedule", lang+" local topic #schedule"] +
            [lang+" local topic #"+a for a in SECTIONS[9:]], "Wrong page or language")
    require(checks.count("help keeps modal decision and run intact") == 2 and
            {"menu F1 never opens either calculation panel", "Back preserves pause and input",
             "unchanged input and controls during F1", "cancel at zero without simulation",
             "no stray guide or connection", "F1 within guide does not open another guide",
             "deep section scrolled into view", "safe confirmation default"}.issubset(checks),
            "State preservation not confirmed")
    require(set(record["screens"]) == SAMPLES, "Missing dialog")
    for item in [record["logSha256"], *record["screens"].values()]:
        check_sha(item)


def verify_console(data, windows):
    require(data["keys"] == 34 and data["ru"] == data["en"], "Guide outputs differ")
    record = data["ru"]
    require(record["options"] == (34 if windows else 33) and record["ticks"] == 3200 and
            record["events"] == dict(PGenerator=[], CSNM=[817, 2417], IaF=[820, 2420]),
            "Console example drift")
    require(set(record["files"]) == set(record["events"]), "Missing signal")
    for digest in record["files"].values():
        check_sha(digest)


def validate(data):
    require(data["scope"] == "11.01" and data["coverage"] == "partial" and data["status"] == "passed",
            "Invalid scope")
    check_sha(data["guideSha256"])
    require(len(data["guide"]) == 34 and sum(p["headings"] for p in data["guide"].values()) == 368 and
            len(data["figures"]) == 10 and len(data["consoleKeys"]) == 34 and
            data["consoleKeys"]["-S"] == "save" and data["consoleKeys"]["-s"] == "run", "Wrong index")
    for item in data["guide"].values():
        check_sha(item["sourceSha256"])
    for item in data["figures"].values():
        check_sha(item["sha256"])
    local = data["local"]
    for digest in local["programs"].values():
        check_sha(digest)
    verify_console(local["console"], True)
    for name in ("chromium", "firefox"):
        verify_browser(local["browsers"][name], name, data)
    for lang in ("ru", "en"):
        verify_dialog(local["dialogs"][lang], lang, local["dialogs"]["ru"]["mapping"])
    require(set(data["hosts"]) == {"L11", "L12"}, "Missing host")
    for machine, version in (("L11", "5.15.3"), ("L12", "6.2.4")):
        row = data["hosts"][machine]
        require(not row["windows"] and row["qt"] == version and
                row["builds"] == {"NeuroModelerConsole": 2, "NeuroModeler": 11},
                "Unverified desktop")
        for name in ("reportsSha256", "inputsSha256", "compilerSha256"):
            check_sha(row[name])
        for item in row["programs"].values():
            check_sha(item)
        verify_console(row["console"], False)
        for browser in ("chromium", "firefox"):
            verify_browser(row["browsers"][browser], browser, data)
        for lang in ("ru", "en"):
            verify_dialog(row["dialogs"][lang], lang, local["dialogs"][lang]["mapping"])
    require(data["hosts"]["L11"]["console"] == data["hosts"]["L12"]["console"], "Linux signal mismatch")
    images = {"GuideContents": local["browsers"]["chromium"]["screens"]["contents"],
              "GuideConfirm": local["dialogs"]["ru"]["screens"]["confirm-start"]}
    for name, digest in images.items():
        require(sha256((DOC/"Images"/(name+".png")).read_bytes()).hexdigest() == digest, "Changed example")
    for suite, count in zip([*data["initial"], data["regression"]], (12, 4, 57), strict=True):
        check_sha(suite["logSha256"])
        require(len(suite["tests"]) == len(set(suite["tests"])) == count, "Missing regression")
    require(all("ResearchPortal.Guide."+test in data["regression"]["tests"] for test in
                ("Console", "Source", "Designer", "chromium", "firefox")), "Incomplete integrated tests")


class GuideEvidence(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DOC/"ManualEvidence.json").read_bytes(), object_pairs_hook=json_object)

    def test_interactions(self):
        validate(self.data)

    def test_separate_windows_builds(self):
        data = json.loads((DOC/"ManualWindowsEvidence.json").read_bytes(), object_pairs_hook=json_object)
        self.assertEqual(data["scope"], "11.01")
        self.assertEqual(data["coverage"], "partial")
        self.assertEqual(data["ref"], "44860bd0832ccabd736231a65583682c3d5c3b8f")
        agents = data["hosts"]
        self.assertEqual(set(agents), {"08", "15"})
        self.assertEqual(agents["08"]["package"], agents["15"]["package"])
        self.assertEqual(agents["08"]["manifest"], agents["15"]["manifest"])
        for machine, row in agents.items():
            self.assertEqual(row["revision"], data["ref"])
            self.assertEqual((row["byteMatch"], row["lineEndings"]), (1993, 1417))
            self.assertEqual(row["package"]["entries"], 3410)
            self.assertEqual(row["qt"], "5.15.2")
            self.assertEqual(row["gui"], "offscreen")
            self.assertFalse(row["networkOption"])
            self.assertTrue(row["nmsdkVersion"].startswith("0.0.0.0"))
            for key in ("manifest", "gitProofSha256", "reportSha256"):
                check_sha(row[key])
            for exe in row["executables"].values():
                check_sha(exe)
            verify_console(row["console"], True)
            self.assertEqual(row["console"], self.data["local"]["console"])
            for lang in ("ru", "en"):
                verify_dialog(row["dialogs"][lang], lang, self.data["local"]["dialogs"][lang]["mapping"])
            self.assertEqual(list(row["browsers"]), ["chromium"] if machine == "08" else [])
            for engine, result in row["browsers"].items():
                verify_browser(result, engine, self.data)

    def test_partial_or_mismatched_results(self):
        for fault in ("key", "scope", "figure", "address", "tick", "event", "language", "browser", "suite"):
            data = deepcopy(self.data)
            local = data["local"]
            if fault == "key":
                data["consoleKeys"]["-s"] = "save"
            if fault == "scope":
                data["coverage"] = "complete"
            if fault == "figure":
                local["browsers"]["firefox"]["figures"]["scale"][0] = 0
            if fault == "address":
                local["dialogs"]["ru"]["mapping"]["nmApplicationRun"] = "index.html"
            if fault == "tick":
                for lang in ("ru", "en"):
                    local["console"][lang]["ticks"] = 3199
            if fault == "event":
                local["console"]["en"]["events"]["IaF"][1] = 2417
            if fault == "language":
                local["dialogs"]["en"]["checks"] = local["dialogs"]["ru"]["checks"]
            if fault == "browser":
                local["browsers"]["chromium"]["requests"].append("/api/runs")
            if fault == "suite":
                data["regression"]["tests"].remove("ResearchPortal.Guide.Console")
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                validate(data)
