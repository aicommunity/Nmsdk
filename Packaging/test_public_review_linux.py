"""Offline reconciliation of both public portals with the direct Linux Fig5 trial."""
from pathlib import Path
import unittest

from coordinate_network import validate
from distribution_identity import PROFILES
from layout import load, sha


DOC = Path(__file__).resolve().parents[1] / "Docs/ResearchPortal"


class PublicReviewLinux(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = load(DOC / "PublicReviewLinux.json")
        cls.build = cls.proof["identity"]

    def test_build_and_review(self):
        proof, source = self.proof, self.proof["source"]
        self.assertEqual(proof["scope"], "build-test")
        self.assertIs(proof["releaseAuthorized"], False)
        self.assertIs(proof["cleanSystem"], False)
        self.assertEqual(source["base"], "fa35e2b9a0b1d8aceaa3c787433ae359227f11b5")
        self.assertEqual(source["sha256"], "2238f8eb1cd69a2e00efc6132feea3d0fdea68c7658ed2cd3159f189db8ed06b")
        self.assertEqual(self.build["snapshot"], source["sha256"])
        self.assertEqual((self.build["system"], self.build["version"]), ("linux", "0.0.0.24"))
        self.assertEqual(self.build["version"], source["version"])
        self.assertEqual(set(self.build["images"]), {k + "/" + n for k, names in PROFILES.items() for n in names})
        self.assertEqual(proof["librariesFromFull"],
                         load(DOC / "CoherentBuild.json")["systems"]["linux"]["components"]["Full"]["sha256"])
        for key in ("standard", "developer"):
            self.assertEqual(proof["tests"][key], ["Paths", "Portal", "Registry", "Rejections", "Resources", "Stdp"])
            review = proof["review"][key]
            self.assertEqual(review["profile"], key)
            self.assertEqual(review["version"], self.build["version"])
            self.assertEqual(review["snapshot"], self.build["snapshot"])
            self.assertEqual(review["policy"], source["policyLF"])
            self.assertEqual(review["revision"], "694857801da5c50f84e7d6e8ebe96fe764e11ed54b7c77a55b9d422cd183a989")
            self.assertEqual(review["assets"], "a79f167c17c30741dcd0d9f1b2b2dc34c8b1ee3ee115ca9ed77a3aba201b8c24")
            self.assertEqual(review["requests"], {"default": 40, "workspace": 40})
            self.assertEqual(review["exeSha256"], self.build["images"][key + "/NeuroModelerPortal"]["sha256"])

    def test_direct_and_interrupted(self):
        trial = self.proof["direct"]
        self.assertEqual((trial["client"], trial["server"]), ("12", "11"))
        self.assertIs(trial["direct"], True)
        self.assertEqual(trial["snapshot"], self.build["snapshot"])
        validate(trial["info"], trial["reports"], build_only=True, transfer=True, nested=True)
        programs = {name.lower(): self.build["images"]["standard/NeuroModeler" + name]["sha256"]
                    for name in ("Console", "Compute", "Portal", "Dispatcher")}
        for role in ("client", "serve"):
            self.assertEqual(trial["info"][role]["binaries"], programs)
            self.assertEqual(trial["info"][role]["version"], self.build["version"])
        loss = self.proof["interrupted"]
        self.assertEqual(loss["binaries"], programs)
        self.assertEqual((loss["status"], loss["restarts"]), ("passed", 2))
        self.assertEqual(loss["calculation"], trial["reports"]["client"]["calculation"])
        rows = {r["id"]: r for r in loss["runs"]}
        self.assertEqual(len(rows), 2)
        old, fresh = rows[loss["original"]], rows[loss["replacement"]]
        self.assertEqual((old["state"], old["receiptSha256"]), ("failed", ""))
        self.assertEqual((fresh["state"], fresh["ticks"]), ("completed", 3200))
        self.assertTrue(sha(fresh["receiptSha256"]))
        self.assertEqual(len(self.proof["failed"]), 2)
        for failure in self.proof["failed"]:
            self.assertEqual((failure["route"], failure["phase"], failure["reason"]),
                             ("L11-L12", "tcp-connect", "timeout"))
            self.assertTrue(sha(failure["logSha256"]))
