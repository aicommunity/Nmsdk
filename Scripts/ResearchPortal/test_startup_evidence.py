"""Keep command help, GUI automation and service tests distinct in stage 11."""
import json
import unittest

from inventory import json_object
from test_manual_evidence import DOC, check_sha


class StartupEvidence(unittest.TestCase):
    def test_rebuilds(self):
        data = json.loads((DOC/"StartupEvidence.json").read_bytes(), object_pairs_hook=json_object)
        self.assertEqual((data["scope"], data["coverage"], data["status"]), ("11.01", "partial", "passed"))
        suite = data["regression"]
        self.assertEqual((len(set(suite["tests"])), suite["python"]), (34, 400))
        for test in ("DesktopStart", "ServiceStart", "Startup", "Console", "Source", "chromium", "firefox"):
            self.assertIn("ResearchPortal.Guide."+test, suite["tests"])
        for digest in (suite["logSha256"], data["guideSha256"], data["testSha256"]):
            check_sha(digest)
        self.assertEqual(set(data["hosts"]), {"local", "L11", "L12"})
        control = "a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e"
        for key, qt in (("local", "5.15.2"), ("L11", "5.15.3"), ("L12", "6.2.4")):
            host = data["hosts"][key]
            self.assertEqual(host["qt"], qt)
            linux = key != "local"
            if linux:
                self.assertEqual(host["inputs"], 487)
                self.assertGreater(host["recompiled"], 0)
                for name in ("reportsSha256", "compilerSha256", "inputsSha256", "builtSha256",
                             "mocsSha256", "donorsSha256"):
                    check_sha(host[name])
            for browser in ("chromium", "firefox"):
                report = host["browsers"][browser]
                self.assertEqual((report["guideSha256"], report["status"], report["browser"]),
                                 (data["guideSha256"], "passed", browser))
                fields = ["pages", "headings", "links", "keys", "guiKeys", "serviceKeys", "uniqueKeys", "optionTargets"]
                self.assertEqual([report[field] for field in fields], [36, 395, 161, 34, 15, 13, 45, 67])
            row = host["startup"]
            self.assertEqual((row["conflicts"], row["control"]), (2, control))
            check_sha(row["exe"])
            for name, count in (("Portal", 7), ("Dispatcher", 11), ("Compute", 8)):
                service = row["services"][name]
                self.assertEqual((service["keys"], service["queries"]), (count - int(linux), 4 - int(linux)))
                check_sha(service["exe"])
            desktop = row["desktop"]["ru"]
            self.assertEqual(desktop, row["desktop"]["en"])
            self.assertEqual((desktop["keys"], desktop["queries"]), (15 - int(linux), 4 - int(linux)))
            self.assertEqual(desktop["ticks"], {"CSNM": 3200, "IaF": 3200, "PGenerator": 3200})
            self.assertEqual(set(desktop["files"]), set(desktop["ticks"]))
            for digest in desktop["files"].values():
                check_sha(digest)
