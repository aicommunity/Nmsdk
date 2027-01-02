"""Reconcile both Windows portals, the Linux server and actual browser runs."""
import unittest

from coordinate_network import validate
from distribution_identity import PROFILES
from layout import sha
from test_candidate_pilots import DOC, PilotChecks, read


class PublicReviewWindows(PilotChecks, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = read(DOC / "PublicReviewWindows.json")
        cls.linux = read(DOC / "PublicReviewLinux.json")
        cls.runs = cls.proof["pilots"]
        cls.programs = cls.proof["direct"]["info"]["client"]["binaries"]

    def test_same_portals(self):
        proof, linux = self.proof, self.linux
        for key in ("source", "manifestSha256", "tests", "scope"):
            self.assertEqual(proof[key], linux[key])
        self.assertIs(proof["releaseAuthorized"], False)
        self.assertIs(proof["cleanSystem"], False)
        self.assertTrue(sha(proof["summarySha256"]))
        self.assertEqual(proof["librariesFromFull"],
                         read(DOC / "CoherentBuild.json")["systems"]["windows"]["components"]["Full"]["sha256"])
        build = proof["identity"]
        self.assertEqual(build["snapshot"], proof["source"]["sha256"])
        self.assertEqual((build["system"], build["version"]), ("windows", "0.0.0.24"))
        self.assertEqual(set(build["images"]), {k + "/" + n for k, names in PROFILES.items() for n in names})
        for profile in ("standard", "developer"):
            exe = build["images"][profile + "/NeuroModelerPortal"]["sha256"]
            self.assertTrue(sha(exe))
            self.assertEqual(proof["review"][profile], dict(linux["review"][profile], exeSha256=exe))

    def test_recovered_project(self):
        trial = self.proof["direct"]
        self.assertIs(trial["direct"], True)
        self.assertEqual((trial["client"], trial["server"]), ("8", "11"))
        self.assertEqual(trial["snapshot"], self.proof["identity"]["snapshot"])
        validate(trial["info"], trial["reports"], build_only=True, transfer=True, nested=True)
        self.assertEqual(trial["info"]["client"]["privateImage"], self.proof["manifest"])
        for role, proof in (("client", self.proof), ("serve", self.linux)):
            images = proof["identity"]["images"]
            expected = {name.lower(): images["standard/NeuroModeler" + name]["sha256"]
                        for name in ("Console", "Compute", "Portal", "Dispatcher")}
            self.assertEqual(trial["info"][role]["binaries"], expected)
            self.assertEqual(trial["info"][role]["version"], proof["source"]["version"])
        previous = read(DOC / "CandidateBuild.json")["direct"]
        linux = self.linux["direct"]
        for current, route in ((trial, "W08-L12"), (linux, "L11-L12")):
            self.assertEqual(current["reports"]["client"]["calculation"],
                             previous[route]["reports"]["client"]["calculation"])
        # Text output hashes are platform-specific. Compare the numeric trace across platforms.
        for key in ("trace", "ticks", "columns"):
            self.assertEqual(trial["reports"]["client"][key], self.linux["direct"]["reports"]["client"][key])

    def test_reopen_completed_iris(self):
        record = read(DOC / "IrisReopenWindows.json")
        series = self.runs["iris"]
        self.assertEqual((record["scope"], record["version"]), ("reopen", self.proof["source"]["version"]))
        self.assertEqual(record["outputs"], series["measurement"]["outputs"])
        self.assertEqual(set(record["browsers"]), {"chromium", "firefox"})
        for disabled, enabled in record["browsers"].values():
            self.assertIs(disabled["solverEnabled"], False)
            self.assertEqual(enabled, dict(disabled, solverEnabled=True,
                                           acknowledgement=dict(ok=True, queue=series["queue"], id=series["id"])))
            self.assertEqual(disabled["id"], series["id"])
            self.assertEqual(disabled["receiptSha256"], series["measurement"]["receiptSha256"])
            self.assertEqual(disabled["files"], 27)
            for key in ("unchanged", "reload", "offlineHidden"):
                self.assertIs(disabled[key], True)
            self.assertIs(disabled["automaticCredit"], False)

    def test_developer_lesson(self):
        variants = read(DOC / "InstalledDeveloperWindows.json")["variants"]
        expected = [[variants[k]["signals"][run] for k in ("control", "half")] for run in ("save", "designer")]
        self.assertEqual(set(self.proof["lesson"]), {"chromium", "firefox"})
        for report in self.proof["lesson"].values():
            self.assertEqual((report["transport"], report["status"]), ("portal", "passed"))
            self.assertIs(report["localFilesOnly"], True)
            self.assertIs(report["keyboardPicker"], True)
            self.assertEqual(report["topics"], [f"{i:02}" for i in range(1, 10)])
            self.assertEqual(report["signals"], expected)
