"""Audit the recorded F1 sessions without requiring the original GUI machines."""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from inventory import json_object, require
from test_manual_evidence import DOC, check_sha, verify_console


def validate(data):
    require((data["scope"], data["coverage"], data["status"]) == ("11.01", "partial", "passed"), "Wrong scope")
    mapping = data["assignments"]
    require(len(mapping) == 92 and mapping["neuronLabCopy"] == "neuron-lab.html#designer" and
            mapping["configureLane"] == mapping["configureSeries"] == "neuron-lab.html#channel" and
            mapping["startSeries"] == "neuron-lab.html#series", "Changed command")
    suite = data["regression"]
    check_sha(suite["logSha256"])
    require(len(set(suite["tests"])) == 24 and suite["python"] == 323 and
            all("ResearchPortal."+test in suite["tests"] for test in
                ("Guide.NeuronLab", "Guide.DesignActions", "Guide.Designer", "Guide.chromium", "Guide.firefox",
                 "Guide.Source", "Guide.Console", "Lab.Http", "LabControl.Http", "LabExit.Http", "Fig5.Pilot")),
            "Missing tests")
    check_sha(data["guideSha256"])
    require(set(data["hosts"]) == {"L11", "L12"}, "Missing host")
    for machine, version in (("local", "5.15.2"), ("L11", "5.15.3"), ("L12", "6.2.4")):
        row = data["local"] if machine == "local" else data["hosts"][machine]
        require(row["qt"] == version and row["windows"] == (machine == "local"), "Build mismatch")
        if not row["windows"]:
            for name in ("reportsSha256", "inputsSha256", "compilerSha256"):
                check_sha(row[name])
        for item in row["programs"].values():
            check_sha(item)
        verify_console(row["console"], row["windows"])
        for name in ("chromium", "firefox"):
            browser = row["browsers"][name]
            require(browser["browser"] == name and browser["status"] == "passed" and
                    browser["guideSha256"] == data["guideSha256"] and
                    (browser["headings"], browser["links"]) == (384, 122), "Wrong web edition")
        for lang, other in (("ru", "en"), ("en", "ru")):
            session = row["dialogs"][lang]
            require(session["language"] == lang and session["guide_sha256"] == data["guideFiles"][lang],
                    "Wrong manual")
            for key in ("guide_sha256", "trace_sha256", "logSha256"):
                check_sha(session[key])
            require(session["phase"] == "cancelled" and session["hz"] == 8000 and 1 < session["ticks"] < 3200,
                    "Expected a partially saved Fig5 run")
            lines = data["protocols"][lang]
            require(sha256(("\n".join(lines)+"\n").encode()).hexdigest() == session["logSha256"] and
                    len(lines)-1 == session["total"] == 130 and lines[-1] == "DONE help" and
                    all(line.startswith("OK ") for line in lines[:-1]), "Different log")
            topics = ("model structure stimulus series-plan series-plan diagram layout channel channel channel "
                      "export run run until run").split()
            require([line.partition("#")[2] for line in lines if line.startswith("OK "+lang+" F1 #")] ==
                    session["topics"] == topics and lines.count("OK "+other+" F1 #series-plan") == 1, "Wrong topics")
            expected = {"unique local F1 owner": 14, "ready for F1": 14, "actual focus": 9, "return from help": 14,
                        "F1 dismissed menu without action": 5}
            expected.update(dict.fromkeys(("modal guide released and reference unchanged", "deep anchor visible",
                                           "no recursion inside the guide", "help never started a calculation",
                                           "one real sample", "F1 preserved pause and single sample",
                                           "F1 did not send Pause", "explicit pause", "only the explicit Stop ended the run",
                                           "window and workspace agree 01-checked"), 1))
            require(session["counts"] == expected and all(
                sum(line.startswith("OK "+msg) for line in lines) == n for msg, n in expected.items()), "Missing guard")
            require(set(session["screens"]) == set(session["captures"]) ==
                    {"series", "diagram-menu", "lanes-menu", "channel", "resume", "until-menu", "pause"}, "Missing view")
            for item in session["screens"].values():
                check_sha(item)


class LabEvidence(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DOC/"LabHelpEvidence.json").read_bytes(), object_pairs_hook=json_object)

    def test_artifacts(self):
        validate(self.data)

    def test_bad_evidence(self):
        for fault in ("wrong action", "changed log", "menu", "wrong language", "pause", "complete", "edition"):
            data = deepcopy(self.data)
            host = data["hosts"]["L12"]
            session = host["dialogs"]["ru"]
            if fault == "wrong action":
                session["topics"][3] = "series"
            if fault == "changed log":
                data["protocols"]["en"].pop()
            if fault == "menu":
                session["counts"]["F1 dismissed menu without action"] -= 1
            if fault == "wrong language":
                session["guide_sha256"] = data["guideFiles"]["en"]
            if fault == "pause":
                session["counts"]["F1 preserved pause and single sample"] = 0
            if fault == "complete":
                session["ticks"] = 3200
            if fault == "edition":
                host["browsers"]["firefox"]["headings"] = 364
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                validate(data)
