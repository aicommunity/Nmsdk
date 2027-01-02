"""Audit the cross-platform diagram help results, including the first incomplete exports."""
from copy import deepcopy
import json
import unittest

from inventory import json_object, require
from test_manual_evidence import DOC, check_sha


def validate(data):
    require((data["scope"], data["coverage"], data["status"]) == ("11.01", "partial", "passed"), "Wrong scope")
    mapping = data["assignments"]
    require(len(mapping) == 38 and len(set(mapping.values())) == 15, "Wrong coverage")
    for key, target in (("UModernDiagramNodeItem::key/Qt::Key_Return","ports"),
                        ("UModernDiagramWidget::key/Ctrl+F","search"),
                        ("UModernDiagramContextMenu::m_actionFinishSwitching","switch")):
        require(mapping[key] == "modern-diagram.html#"+target, "Wrong command")
    require(sum(topic == "designer.html#description" for topic in mapping.values()) == 6, "Wrong project commands")
    suite = data["regression"]
    check_sha(suite["logSha256"])
    require(len(set(suite["tests"])) == 25 and suite["python"] == 338 and
            all("ResearchPortal."+test in suite["tests"] for test in
                ("Guide.Diagram", "Diagram.Build", "Guide.Shared", "Guide.Training", "Guide.NeuronLab",
                 "Guide.DesignActions", "Guide.Designer", "Guide.chromium", "Guide.firefox",
                 "Guide.Source", "Guide.Console", "Live.Http", "Native.Http", "Application.Http")),
            "Missing tests")
    check_sha(data["guideSha256"])
    require(set(data["hosts"]) == set(data["retries"]) == {"L11", "L12"}, "Missing host")
    for machine, version in (("local", "5.15.2"), ("L11", "5.15.3"), ("L12", "6.2.4")):
        row = data["local"] if machine == "local" else data["hosts"][machine]
        require(row["dialogs"] == {"qt":version, "ru":27, "en":27} and row["windows"] == (machine == "local"),
                "Build or interaction mismatch")
        if not row["windows"]:
            for name in ("reportsSha256", "inputsSha256", "compilerSha256", "donorsSha256", "builtSha256", "mocsSha256"):
                check_sha(row[name])
            trial = data["retries"][machine]
            check_sha(trial["firstInputs"])
            require(trial["firstInputs"] != row["inputsSha256"] and trial["cause"] == "UHelpWindow.h" and
                    trial["stage"] == "compile-driver" and row["inputs"] == 445 and
                    row["recompiled"] > 6 and row["reused"] > 0, "Missing rebuild")
        require(set(row["programs"]) == {"driver","portal","gui"}, "Incomplete installation")
        for item in row["programs"].values():
            check_sha(item)
        for name in ("chromium", "firefox"):
            browser = row["browsers"][name]
            require(browser["browser"] == name and browser["status"] == "passed" and
                    browser["guideSha256"] == data["guideSha256"] and
                    (browser["headings"], browser["links"]) == (384, 126), "Wrong web edition")


class DiagramHelpEvidence(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DOC/"DiagramHelpEvidence.json").read_bytes(), object_pairs_hook=json_object)

    def test_artifacts(self):
        validate(self.data)

    def test_mutations(self):
        for fault in ("wrong action", "missing action", "missing request", "missing retry", "guide"):
            data = deepcopy(self.data)
            host = data["hosts"]["L11"]
            if fault == "wrong action":
                data["assignments"]["UModernDiagramContextMenu::m_actionFinishSwitching"] = "modern-diagram.html#create"
            if fault == "missing action":
                data["assignments"].popitem()
            if fault == "missing request":
                host["dialogs"]["ru"] -= 1
            if fault == "missing retry":
                host["inputsSha256"] = data["retries"]["L11"]["firstInputs"]
            if fault == "guide":
                host["browsers"]["firefox"]["guideSha256"] = "0"*64
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                validate(data)
