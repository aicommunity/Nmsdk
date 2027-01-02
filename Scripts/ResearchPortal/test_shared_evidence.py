"""Audit shared help records independently from the current manual edition."""
from copy import deepcopy
import json
import unittest

from inventory import json_object, require
from test_manual_evidence import DOC, check_sha


def validate(data):
    require((data["scope"], data["coverage"], data["status"]) == ("11.01", "partial", "passed"), "Wrong scope")
    mapping = data["assignments"]
    require({k:len(v) for k,v in mapping.items()} ==
            {"designer": 18, "neuron-lab": 23, "structural-training": 25}, "Wrong coverage")
    for mode, home, manual in (("designer", "index.html#mode", "index.html#manual"),
                               ("neuron-lab", "neuron-lab.html#mode", "neuron-lab.html#help"),
                               ("structural-training", "training-controls.html#navigation", "training-controls.html#navigation")):
        require(mapping[mode]["ScenarioLauncher::open"] == home and
                mapping[mode]["UHelpWindow::m_homeButton"] == manual, "Lost owner")
    suite = data["regression"]
    check_sha(suite["logSha256"])
    require(len(set(suite["tests"])) == 23 and suite["python"] == 333 and
            all("ResearchPortal."+test in suite["tests"] for test in
                ("Guide.Shared", "Guide.Training", "Guide.NeuronLab", "Guide.DesignActions", "Guide.Designer",
                 "Guide.chromium", "Guide.firefox", "Guide.Source", "Guide.Console", "Training.Archive",
                 "Training.Exit", "Desktop.Windows", "Lab.Http", "Live.Http", "Native.Http", "Application.Http")),
            "Missing tests")
    check_sha(data["guideSha256"])
    require(set(data["hosts"]) == {"L11", "L12"}, "Missing host")
    for machine, version in (("local", "5.15.2"), ("L11", "5.15.3"), ("L12", "6.2.4")):
        row = data["local"] if machine == "local" else data["hosts"][machine]
        require(row["dialogs"]["qt"] == version and row["windows"] == (machine == "local"), "Build mismatch")
        if not row["windows"]:
            for name in ("reportsSha256", "inputsSha256", "compilerSha256", "donorsSha256", "builtSha256"):
                check_sha(row[name])
        for item in row["programs"].values():
            check_sha(item)
        for name in ("chromium", "firefox"):
            browser = row["browsers"][name]
            require(browser["browser"] == name and browser["status"] == "passed" and
                    browser["guideSha256"] == data["guideSha256"] and
                    (browser["headings"], browser["links"]) == (384, 123), "Wrong web edition")
        for lang in ("ru", "en"):
            require(row["dialogs"][lang] == dict(language=lang, f1=138, visits=98, modal=6, pictures=12),
                    "Missing interaction")


class SharedHelpEvidence(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DOC/"SharedHelpEvidence.json").read_bytes(), object_pairs_hook=json_object)

    def test_artifacts(self):
        validate(self.data)

    def test_mutations(self):
        for fault in ("wrong owner", "missing action", "missing dialog", "missing picture", "guide"):
            data = deepcopy(self.data)
            host = data["hosts"]["L11"]
            if fault == "wrong owner":
                data["assignments"]["designer"]["ScenarioLauncher::open"] = "neuron-lab.html#mode"
            if fault == "missing action":
                host["dialogs"]["ru"]["visits"] -= 1
            if fault == "missing dialog":
                host["dialogs"]["en"]["modal"] -= 1
            if fault == "missing picture":
                host["dialogs"]["ru"]["pictures"] -= 1
            if fault == "guide":
                host["browsers"]["firefox"]["guideSha256"] = "0"*64
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                validate(data)
