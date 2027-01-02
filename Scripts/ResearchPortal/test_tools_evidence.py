"""Check the evidence for the inspector, watch tools and auxiliary dialogs."""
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
    check_sha(data["controls"]["matrix"])
    check_sha(data["driver"])
    require([data["controls"][key] for key in ("files", "topics", "receivers")] == [12, 43, 243], "Incomplete map")
    suite = data["regression"]
    check_sha(suite["logSha256"])
    require(len(set(suite["tests"])) == 31 and suite["python"] == 389 and
            all("ResearchPortal."+test in suite["tests"] for test in
                ("Guide.Tools", "Tools.Build", "Components.chromium", "Components.firefox",
                 "Guide.ComponentActions", "Guide.WindowActions", "Guide.Diagram", "Diagram.Build", "Guide.Shared", "Guide.Training",
                 "Guide.NeuronLab", "Guide.DesignActions", "Guide.Designer", "Guide.chromium", "Guide.firefox",
                 "Guide.Source", "Guide.Console", "Live.Http", "Native.Http", "Application.Http")), "Missing tests")
    check_sha(data["guideSha256"])
    require(set(data["hosts"]) == {"L11","L12"}, "Missing host")
    require([entry["id"] for entry in data["trials"]] == [
        "xtg01", "xtgpr01", "xtgpr02", "xtgprobe04"], "Missing earlier result")
    for entry in data["trials"]:
        require(entry["result"].startswith(("C2065 ", "QMessageBox ", "QWizard ")), "Wrong earlier outcome")
        check_sha(entry["logSha256"])
    for machine, version in (("local", "5.15.2"), ("L11", "5.15.3"), ("L12", "6.2.4")):
        row = data["local"] if machine == "local" else data["hosts"][machine]
        require(row["qt"] == version and row["windows"] == (machine == "local"), "Build mismatch")
        if not row["windows"]:
            for name in ("rerun", "originalTools", "wizardInputs"):
                check_sha(row[name])
            for name in ("reportsSha256", "inputsSha256", "compilerSha256", "donorsSha256", "builtSha256", "mocsSha256"):
                check_sha(row[name])
            require(row["inputs"] == 480 and row["recompiled"] == 53 and row["reused"] == 98, "Missing rebuild")
        require(set(row["programs"]) == {"driver","portal","gui","tools"}, "Incomplete installation")
        for item in row["programs"].values():
            check_sha(item)
        for name in ("chromium", "firefox"):
            browser = row["browsers"][name]
            require(browser["browser"] == name and browser["status"] == "passed" and
                    browser["guideSha256"] == data["guideSha256"] and
                    (browser["headings"], browser["links"]) == (379, 149), "Wrong web edition")
        probe = row["tools"]
        require(probe["unchangedRegistry"] is True and probe["projectFiles"] == 0 and
                probe["qt"] == version, "Side effect or wrong probe")
        for lang in ("ru","en"):
            require(probe[lang] == {"f1":65, "actions":39, "modal":10, "releasedChartMenus":11},
                    "Incomplete dialog test")
            dialog = row["dialogs"][lang]
            check_sha(dialog["logSha256"])
            check_sha(dialog["textSha256"])
            require(dialog["textSha256"] == data["local"]["dialogs"][lang]["textSha256"], "Diverging text")
            expected = [r["registered"]+"."+r["property"] for r in mapping]
            require(dialog["checks"] == 63 and dialog["visits"] == expected, "Missing visit")
            require(set(dialog["screens"]) == {f"component-{i:02}" for i in range(1,6)} |
                    {"inspector-menu-edit", "inspector-xml-window"}, "Missing view")
            for digest in dialog["screens"].values():
                check_sha(digest)


class ToolsHelpEvidence(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DOC/"ToolsHelpEvidence.json").read_bytes(), object_pairs_hook=json_object)

    def test_artifacts(self):
        validate(self.data)

    def test_mutations(self):
        for fault in ("wrong unit", "missing property", "missing request", "missing attempt", "text", "guide",
                      "command", "menu", "side effect", "missing topic", "missing view"):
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
            if fault == "command":
                host["tools"]["en"]["actions"] -= 1
            if fault == "menu":
                host["tools"]["ru"]["releasedChartMenus"] = 0
            if fault == "side effect":
                host["tools"]["unchangedRegistry"] = False
            if fault == "missing topic":
                data["controls"]["topics"] -= 1
            if fault == "missing view":
                host["dialogs"]["ru"]["screens"].pop("inspector-xml-window")
            if fault == "guide":
                host["browsers"]["firefox"]["guideSha256"] = "0"*64
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                validate(data)
