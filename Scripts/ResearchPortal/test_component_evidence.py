"""Check the evidence for type-specific inspector help."""
from copy import deepcopy
import json
import unittest

from inventory import json_object, require
from test_manual_evidence import DOC, check_sha


def validate(data):
    require((data["scope"], data["coverage"], data["status"]) == ("11.01", "partial", "passed"), "Wrong scope")
    mapping = data["assignments"]
    require([(r["library"], r["registered"], r["property"], r["unit"]) for r in mapping] == [
        ("PulseLibrary", "NPGenerator", "Amplitude", ""),
        ("PulseLibrary", "NArticleNeuron", "Gain", ""),
        ("BasicLib", "UStatisticDoubleMatrix", "TimeInterval", "с"),
        ("CvBasicLib", "BStatisticSimple", "TimeInterval", "мс"),
        ("PulseLibrary", "NNeuronLearner", "HistoricalCompatibility", "")], "Wrong reference")
    inventory = data["catalogue"]
    require((inventory["families"], inventory["components"], inventory["implementations"], inventory["fields"]) ==
            (36, 325, 166, 9680) and inventory["scope"] == {"base": 2925, "family": 6087, "type": 668},
            "Mismatched specificity")
    require(inventory["xmlAssignments"] == {"Fig5": 56, "Iris2022": 36} and inventory["identifiersInXml"] == 78,
            "Missing projects")
    require(set(inventory["files"]) == {"Bin/Help/ru/components/"+p for p in ("ComponentGuide.json","properties.json")},
            "Missing volume")
    for value in inventory["files"].values():
        check_sha(value)
    suite = data["regression"]
    check_sha(suite["logSha256"])
    require(len(set(suite["tests"])) == 27 and suite["python"] == 367 and
            all("ResearchPortal."+test in suite["tests"] for test in
                ("Guide.ComponentActions", "Guide.WindowActions", "Guide.Diagram", "Diagram.Build", "Guide.Shared", "Guide.Training",
                 "Guide.NeuronLab", "Guide.DesignActions", "Guide.Designer", "Guide.chromium", "Guide.firefox",
                 "Guide.Source", "Guide.Console", "Live.Http", "Native.Http", "Application.Http")), "Missing tests")
    check_sha(data["guideSha256"])
    require(set(data["hosts"]) == {"L11","L12"}, "Missing host")
    require([entry["id"] for entry in data["trials"]] == ["01", "02"], "Missing earlier result")
    for entry in data["trials"]:
        require(entry["result"].startswith("FAIL "), "Wrong earlier outcome")
        check_sha(entry["logSha256"])
    for machine, version in (("local", "5.15.2"), ("L11", "5.15.3"), ("L12", "6.2.4")):
        row = data["local"] if machine == "local" else data["hosts"][machine]
        require(row["qt"] == version and row["windows"] == (machine == "local"), "Build mismatch")
        if not row["windows"]:
            for name in ("reportsSha256", "inputsSha256", "compilerSha256", "donorsSha256", "builtSha256", "mocsSha256"):
                check_sha(row[name])
            require(row["inputs"] == 456 and row["recompiled"] > 6 and row["reused"] > 0, "Missing rebuild")
        require(set(row["programs"]) == {"driver","portal","gui"}, "Incomplete installation")
        for item in row["programs"].values():
            check_sha(item)
        for name in ("chromium", "firefox"):
            browser = row["browsers"][name]
            require(browser["browser"] == name and browser["status"] == "passed" and
                    browser["guideSha256"] == data["guideSha256"] and
                    (browser["headings"], browser["links"]) == (389, 128), "Wrong web edition")
        for lang in ("ru","en"):
            dialog = row["dialogs"][lang]
            check_sha(dialog["logSha256"])
            check_sha(dialog["textSha256"])
            require(dialog["textSha256"] == data["local"]["dialogs"][lang]["textSha256"], "Diverging text")
            expected = [r["registered"]+"."+r["property"] for r in mapping]
            require(dialog["checks"] == 39 and dialog["visits"] == expected, "Missing visit")
            require(set(dialog["screens"]) == {f"component-{i:02}" for i in range(1,6)}, "Missing view")
            for digest in dialog["screens"].values():
                check_sha(digest)


class ComponentHelpEvidence(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DOC/"ComponentHelpEvidence.json").read_bytes(), object_pairs_hook=json_object)

    def test_windows_rebuilds(self):
        data = json.loads((DOC/"ComponentWindowsEvidence.json").read_bytes(), object_pairs_hook=json_object)
        sources = data["sources"]
        self.assertEqual(sources["reference"], "313b5fabdbf89200815d5f4cb25114bfc87bd0b0")
        self.assertEqual((sources["checked"], sources["inputs"], sources["exact"], sources["endings"],
                          sources["unmatched"]), (3427, 3427, 1964, 1463, []))
        check_sha(sources["archive"])
        hosts = data["hosts"]
        self.assertEqual(set(hosts), {"W08", "W15"})
        for key, host in hosts.items():
            self.assertEqual((host["gui"], host["qt"], host["networkOption"], host["priorBinaries"]),
                             ("offscreen", "5.15.2", False, []))
            self.assertEqual(len(host["executables"]), 5)
            for value in [host["summary"], host["archive"], host["table"], *host["executables"].values()]:
                check_sha(value)
            checks = host["checks"]
            self.assertEqual(checks["diagram"], {"en": 27, "ru": 27, "qt": host["qt"]})
            for lang in ("ru", "en"):
                for name, count, shots in [("design", 390, 2), ("gui", 158, 7), ("window", 220, 3), ("component", 39, 5)]:
                    result = checks[name][lang]
                    self.assertEqual((result["checks"], result["screens"]), (count, shots))
                    check_sha(result["logSha256"])
                run = checks["console"][lang]
                self.assertEqual(run, hosts["W08"]["checks"]["console"]["ru"])
                self.assertEqual((run["ticks"], run["events"]),
                                 (3200, {"CSNM": [817, 2417], "IaF": [820, 2420], "PGenerator": []}))
            self.assertEqual("chromium" in checks, key == "W08")
        browser = hosts["W08"]["checks"]["chromium"]
        self.assertEqual((browser["status"], browser["guideSha256"]), ("passed", self.data["guideSha256"]))

    def test_artifacts(self):
        validate(self.data)

    def test_mutations(self):
        for fault in ("wrong unit", "missing property", "missing request", "missing attempt", "text", "guide"):
            data = deepcopy(self.data)
            host = data["hosts"]["L11"]
            if fault == "wrong unit":
                data["assignments"][2]["unit"] = "мс"
            if fault == "missing property":
                data["assignments"].pop()
            if fault == "missing request":
                host["dialogs"]["ru"]["visits"].pop()
            if fault == "missing attempt":
                data["trials"].pop()
            if fault == "text":
                host["dialogs"]["ru"]["textSha256"] = "0"*64
            if fault == "guide":
                host["browsers"]["firefox"]["guideSha256"] = "0"*64
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                validate(data)
