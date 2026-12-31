"""Audit the recorded training F1 sessions without requiring the original GUI machines."""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from inventory import json_object, require
from test_manual_evidence import DOC, check_sha, verify_console


def validate(data):
    require((data["scope"], data["coverage"], data["status"]) == ("11.01", "partial", "passed"), "Wrong scope")
    mapping = data["assignments"]
    require(len(mapping) == 78 and mapping["applyDelay"]["topic"] == "training-data.html#spikes" and
            mapping["train"]["topic"] == mapping["stop"]["topic"] == "training-controls.html#keys" and
            mapping["openIrisProfile"]["topic"] == "training-history.html#steps", "Changed command")
    suite = data["regression"]
    check_sha(suite["logSha256"])
    require(len(set(suite["tests"])) == 19 and suite["python"] == 328 and
            all("ResearchPortal."+test in suite["tests"] for test in
                ("Guide.Training", "Guide.NeuronLab", "Guide.DesignActions", "Guide.Designer", "Guide.chromium",
                 "Guide.firefox", "Guide.Source", "Guide.Console", "Iris2022.Http", "Training.Archive", "Training.Exit")),
            "Missing tests")
    check_sha(data["guideSha256"])
    require(set(data["hosts"]) == {"L11", "L12"}, "Missing host")
    for machine, version in (("local", "5.15.2"), ("L11", "5.15.3"), ("L12", "6.2.4")):
        row = data["local"] if machine == "local" else data["hosts"][machine]
        require(row["qt"] == version and row["windows"] == (machine == "local"), "Build mismatch")
        if not row["windows"]:
            for name in ("reportsSha256", "inputsSha256", "compilerSha256", "donorsSha256", "initialInputsSha256"):
                check_sha(row[name])
            require(row["initial"]["status"] == ("timeout" if machine == "L12" else "passed"), "Missing first attempt")
            require(row["browserErrors"] == dict.fromkeys(("chromium", "firefox"),
                    "Unexpected pilot data directory or file type"), "Missing deployment error")
            require(set(row["pilotFiles"]) == {"data/Fig5.dat", "data/Fig5.json", "data/Iris2022.json"} and
                    row["pilotFiles"] == data["hosts"]["L11"]["pilotFiles"], "Different pilot inputs")
            for value in row["pilotFiles"].values():
                check_sha(value)
            check_sha(row["initial"]["logSha256"])
            check_sha(row["initial"]["eventsSha256"])
        for item in row["programs"].values():
            check_sha(item)
        verify_console(row["console"], row["windows"])
        for name in ("chromium", "firefox"):
            browser = row["browsers"][name]
            require(browser["browser"] == name and browser["status"] == "passed" and
                    browser["guideSha256"] == data["guideSha256"] and
                    (browser["headings"], browser["links"]) == (384, 123), "Wrong web edition")
        for lang, other in (("ru", "en"), ("en", "ru")):
            session = row["dialogs"][lang]
            require(session["language"] == lang and session["driver_sha256"] == row["programs"]["driver"],
                    "Wrong language or executable")
            require(session["model_time_us"] == 667000, "Expected 667 milliseconds of model time")
            lines = data["protocols"][lang]
            require(sha256(("\n".join(lines)+"\n").encode()).hexdigest() == session["logSha256"] and
                    len(lines)-2 == session["total"] == 136 and lines[-7:] ==
                    ["MODEL_US 667000", "ok explicit stop only", "ok review private training draft 1",
                     "ok cancel keeps draft open", "ok review private training draft 2",
                     "ok explicit discard of private draft", "PASS"] and
                    all(line.startswith("ok ") for line in lines[:-7]), "Different log")
            topics = ("training.html#catalog training.html#create training.html#files "
                      "training-protocols.html#compare training-protocols.html#compare training-protocols.html#single "
                      "training-data.html#encoding training-controls.html#more training-data.html#spikes "
                      "training-data.html#spikes " + "training-controls.html#keys "*4 +
                      "training-plots.html#signal1 training-plots.html#scale").split()
            require([line.split()[-1] for line in lines if line.startswith("ok "+lang+" F1 ")] ==
                    session["topics"] == topics and
                    lines.count("ok "+other+" F1 training-protocols.html#compare") == 1, "Wrong topics")
            pages = {name.split("#")[0] for name in topics}
            require(session["pages"] == {p: data["guideFiles"][lang][p] for p in pages}, "Wrong manual")
            for value in session["pages"].values():
                check_sha(value)
            checks = {"ready": 15, "actual focus": 11, "unique local F1 owner": 15, "return from": 15,
                      "no action from menu help": 4}
            require(all(sum(line.startswith("ok "+message+" ") for line in lines) == n
                        for message, n in checks.items()), "Missing interaction")
            for message in ("no project from help", "Learner and Iris 22", "toolbar left project unsaved",
                            "no recursive guide", "two spike choices", "no spike selected by F1",
                            "guide belongs to modal editor", "unchanged inputs and no training", "editor focus restored",
                            "no training by F1", "paused after a real iteration", "clock, graph and pause preserved"):
                require(lines.count("ok "+message) == 1, message)
            require(set(session["screens"]) == set(session["captures"]) ==
                    {"catalog-help", "toolbar-help", "protocol-help", "dataset-menu", "overlap-help",
                     "input-help", "paused-help", "wave-help"}, "Missing view")
            for item in session["screens"].values():
                check_sha(item)


class TrainingEvidence(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DOC/"TrainingHelpEvidence.json").read_bytes(), object_pairs_hook=json_object)

    def test_artifacts(self):
        validate(self.data)

    def test_bad_evidence(self):
        for fault in ("wrong action", "changed log", "menu", "wrong language", "pause", "units", "edition"):
            data = deepcopy(self.data)
            host = data["hosts"]["L11"]
            session = host["dialogs"]["ru"]
            if fault == "wrong action":
                session["topics"][3] = "training-protocols.html#single"
            if fault == "changed log":
                data["protocols"]["en"].pop()
            if fault == "menu":
                session["screens"].pop("overlap-help")
            if fault == "wrong language":
                session["pages"] = data["local"]["dialogs"]["en"]["pages"]
            if fault == "pause":
                session["model_time_us"] += 500
            if fault == "units":
                session["model_time_us"] = 667
            if fault == "edition":
                host["browsers"]["firefox"]["links"] = 122
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                validate(data)
