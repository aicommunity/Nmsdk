"""Audit help for the workspace, control bar and floating component forms."""
from collections import Counter
from copy import deepcopy
import json
import unittest

from inventory import json_object, require
from test_manual_evidence import DOC, check_sha


def validate(data):
    require((data["scope"], data["coverage"], data["status"]) == ("11.01", "partial", "passed"), "Wrong scope")
    mapping = data["assignments"]
    require(len(mapping) == 26 and len(set(mapping.values())) == 5, "Wrong coverage")
    for key, target in (("UGEngineControlWidget::apply","preset"),
                        ("UGEngineControlWidget::toMdi","hosts"),
                        ("UGuiShellController::m_actionShowWorkspace","layout")):
        require(mapping[key] == "designer.html#"+target, "Wrong command")
    suite = data["regression"]
    check_sha(suite["logSha256"])
    require(len(set(suite["tests"])) == 26 and suite["python"] == 343 and
            all("ResearchPortal."+test in suite["tests"] for test in
                ("Guide.WindowActions", "Guide.Diagram", "Diagram.Build", "Guide.Shared", "Guide.Training",
                 "Guide.NeuronLab", "Guide.DesignActions", "Guide.Designer", "Guide.chromium", "Guide.firefox",
                 "Guide.Source", "Guide.Console", "Live.Http", "Native.Http", "Application.Http")), "Missing tests")
    check_sha(data["guideSha256"])
    require(set(data["hosts"]) == {"L11","L12"}, "Missing host")
    require([entry["id"] for entry in data["trials"]] == ["01","02","03","04","05"], "Missing earlier result")
    for entry in data["trials"][1:]:
        require(entry["result"].startswith("FAIL "), "Wrong earlier outcome")
        check_sha(entry["logSha256"])
    for machine, version in (("local", "5.15.2"), ("L11", "5.15.3"), ("L12", "6.2.4")):
        row = data["local"] if machine == "local" else data["hosts"][machine]
        require(row["qt"] == version and row["windows"] == (machine == "local"), "Build mismatch")
        if not row["windows"]:
            for name in ("reportsSha256", "inputsSha256", "compilerSha256", "donorsSha256", "builtSha256", "mocsSha256"):
                check_sha(row[name])
            require(row["inputs"] == 449 and row["recompiled"] > 6 and row["reused"] > 0, "Missing rebuild")
        require(set(row["programs"]) == {"driver","portal","gui"}, "Incomplete installation")
        for item in row["programs"].values():
            check_sha(item)
        for name in ("chromium", "firefox"):
            browser = row["browsers"][name]
            require(browser["browser"] == name and browser["status"] == "passed" and
                    browser["guideSha256"] == data["guideSha256"] and
                    (browser["headings"], browser["links"]) == (388, 128), "Wrong web edition")
        for lang in ("ru","en"):
            dialog = row["dialogs"][lang]
            check_sha(dialog["logSha256"])
            expected = Counter(mapping.keys())
            expected.update({"UGEngineControlWidget::"+key:n for key,n in
                             (("apply",2),("save",2),("toMdi",1),("addAction/custom-widget",1))})
            require(dialog["checks"] == 220 and Counter(dialog["visits"]) == expected, "Missing visit")
            require(set(dialog["screens"]) == {"strip","floating","factory"}, "Missing view")
            for digest in dialog["screens"].values():
                check_sha(digest)


class WindowHelpEvidence(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DOC/"WindowHelpEvidence.json").read_bytes(), object_pairs_hook=json_object)

    def test_artifacts(self):
        validate(self.data)

    def test_mutations(self):
        for fault in ("wrong action", "missing action", "missing request", "missing attempt", "guide"):
            data = deepcopy(self.data)
            host = data["hosts"]["L11"]
            if fault == "wrong action":
                data["assignments"]["UGEngineControlWidget::apply"] = "designer.html#layout"
            if fault == "missing action":
                data["assignments"].popitem()
            if fault == "missing request":
                host["dialogs"]["ru"]["visits"].pop()
            if fault == "missing attempt":
                data["trials"].pop()
            if fault == "guide":
                host["browsers"]["firefox"]["guideSha256"] = "0"*64
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                validate(data)
