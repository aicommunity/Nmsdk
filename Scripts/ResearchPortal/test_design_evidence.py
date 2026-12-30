"""Verify the frozen Designer action checks independently from newer manuals."""
from copy import deepcopy
import json
import unittest

from inventory import json_object, require
from test_manual_evidence import DOC, check_sha, verify_console


def validate(data):
    require(data["scope"] == "11.01" and data["coverage"] == "partial" and data["status"] == "passed",
            "Wrong scope")
    mapping = data["assignments"]
    require(len(mapping) == 45 and mapping["actionCloneCh"] == mapping["actionCloneChannel"] ==
            "channels-widget.html#edit" and mapping["actionRunNSteps"] == "designer.html#run", "Wrong command")
    check_sha(data["guideSha256"])
    suite = data["regression"]
    check_sha(suite["logSha256"])
    require(len(set(suite["tests"])) == 15 and suite["python"] == 319 and
            all("ResearchPortal.Guide."+test in suite["tests"] for test in
                ("DesignActions", "Designer", "chromium", "firefox", "Source", "Console")),
            "Missing tests")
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
                    (browser["headings"], browser["links"]) == (364, 113), "Wrong web edition")
        for lang in ("ru", "en"):
            observations = row["dialogs"][lang]
            require(len(observations["menu"]) == 38 and len(observations["tools"]) == 7 and
                    set(observations["menu"] + observations["tools"]) == set(mapping) and
                    sorted(mapping) == observations["untriggered"], "Action executed or omitted")
            expected = dict(mapping, **{"compact-clone": mapping["actionCloneChannel"],
                                        "nested-inspector": "component-property-editor.html",
                                        "channel-panel": "channels-widget.html", "home": "index.html"})
            require(observations["readback"] == expected, "F1 target mismatch")
            require(observations["decisions"] == ["compact channel menu", "no compact action", "one guide home",
                                                  "modified F1 ignored", "unmodified Fig5", "PASS"], "Guard missing")
            require(set(observations["screens"]) == {"actionRunNSteps", "actionCloneCh"} and
                    observations["total"] == 377, "Incomplete trace")
            check_sha(observations["logSha256"])
            for item in observations["screens"].values():
                check_sha(item)


class DesignActionEvidence(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DOC/"DesignActionsEvidence.json").read_bytes(), object_pairs_hook=json_object)

    def test_artifacts(self):
        validate(self.data)

    def test_faults(self):
        for fault in ("wrong action", "triggered", "wrong menu", "state", "wrong edition"):
            data = deepcopy(self.data)
            host = data["hosts"]["L11"]
            session = host["dialogs"]["ru"]
            if fault == "wrong action":
                session["readback"]["actionCloneCh"] = "index.html"
            if fault == "triggered":
                session["untriggered"].pop()
            if fault == "wrong menu":
                session["readback"]["compact-clone"] = "designer.html#copy"
            if fault == "state":
                session["decisions"].remove("unmodified Fig5")
            if fault == "wrong edition":
                host["browsers"]["firefox"]["headings"] = 368
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                validate(data)
