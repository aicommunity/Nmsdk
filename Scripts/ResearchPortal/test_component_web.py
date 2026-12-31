"""Cross-check component guide access and browser parity against the inspector edition."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest

from inventory import json_object, require
from test_component_guide import TYPE_HASH, PROPERTY_HASH
from test_manual_evidence import DOC, check_sha


def validate_web(data):
    require((data["scope"], data["coverage"], data["status"]) == ("11.01", "partial", "passed"), "Wrong scope")
    edition = (DOC/"ComponentHelpEvidence.json").read_bytes().replace(b"\r\n", b"\n")
    require(data["componentEdition"] == hashlib.sha256(edition).hexdigest(), "Inspector evidence changed")
    suite = data["regression"]
    check_sha(suite["logSha256"])
    require(len(set(suite["tests"])) == 9 and suite["python"] == 369 and
            all("ResearchPortal."+family+"."+engine in suite["tests"] for family in ("Guide", "Components", "Browser")
                for engine in ("chromium", "firefox")), "Missing browser regression")
    require(set(data["hosts"]) == {"local", "L11", "L12"}, "Missing host")
    baseline = data["hosts"]["local"]["browsers"]["chromium"]["sha256"]
    require(set(baseline) == {"ComponentGuide.json", "properties.json"}, "Missing dictionary")
    for value in baseline.values():
        check_sha(value)
    requests = {"/", "/archive/Fig5.json", "/guide.css", "/guide.js", "/guide.json", "/components.js",
                "/components.css", "/plot.js", "/portal.css", "/portal.js"} | {"/components/"+k for k in baseline}
    for key, qt in (("local", "5.15.2"), ("L11", "5.15.3"), ("L12", "6.2.4")):
        record = data["hosts"][key]
        check_sha(record["portal"])
        if key != "local":
            check_sha(record["reports"])
            check_sha(record["manifest"])
            require(record["inputs"] == 461, "Incomplete Linux manifest")
        require(record["qt"] == qt and set(record["browsers"]) == {"chromium", "firefox"}, "Wrong suite")
        for engine, row in record["browsers"].items():
            require(row["status"] == "passed" and row["browser"] == engine and row["sha256"] == baseline and
                    (row["components"], row["properties"], row["deniedCopies"]) == (325, 9680, 2),
                    "Incomplete coverage")
            require(set(row["requests"]) == requests, "Unexpected request")
            require(set(row["screens"]) == {"editor", "manual-search", "delay", "directory", "mobile", "mode"},
                    "Missing screenshot")
            for value in row["screens"].values():
                check_sha(value)


class ComponentWebEvidence(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DOC/"ComponentWebEvidence.json").read_bytes(), object_pairs_hook=json_object)

    def test_artifacts(self):
        validate_web(self.data)

    def test_current_edition(self):
        portal = Path(__file__).resolve().parents[2]/"App/ResearchPortal"
        script = (portal/"web/components.js").read_text(encoding="utf-8-sig")
        resources = (portal/"Portal.qrc").read_text(encoding="utf-8-sig")
        for name, fingerprint in (("ComponentGuide.json", TYPE_HASH), ("properties.json", PROPERTY_HASH)):
            self.assertIn(f"['{name}','{fingerprint}']", script)
            self.assertIn(f'alias="components/{name}">../../Bin/Help/ru/components/{name}</file>', resources)

    def test_mutations(self):
        for fault in ("denial", "request", "text", "edition"):
            data = deepcopy(self.data)
            row = data["hosts"]["L12"]["browsers"]["firefox"]
            if fault == "denial":
                row["deniedCopies"] -= 1
            if fault == "request":
                row["requests"].append("/dispatch.js")
            if fault == "text":
                row["sha256"]["properties.json"] = "0"*64
            if fault == "edition":
                data["componentEdition"] = "0"*64
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                validate_web(data)
