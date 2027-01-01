"""Check both private component trials against their pinned standalone reference."""
import json
from pathlib import Path
import unittest

from layout import digest, document, sha

DOCS = Path(__file__).resolve().parents[1]/"Docs"/"ResearchPortal"


class ComponentTrials(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = json.loads((DOCS/"ComponentEvidence.json").read_bytes())
        cls.reference = json.loads((DOCS/"StandaloneEvidence.json").read_bytes())

    def test_scope_and_ui(self):
        data = self.evidence
        self.assertTrue(data["localTest"] and data["syntheticContent"])
        for flag in ("accepted","cleanSystem","releaseAuthorized","externalHttps"):
            self.assertIs(data[flag],False)
        self.assertEqual(set(data["native"]),{"windows","linux"})
        self.assertEqual(data["wizardChecks"].count("preset checkboxes"),5)
        self.assertEqual(len(data["wizardChecks"]),28)
        self.assertIn("changed path cannot approve its own index",data["wizardChecks"])
        self.assertIn("Lite preview without downloads",data["wizardChecks"])
        for name,run in data["native"].items():
            target=self.reference["trials"][name]["report"]["target"]
            self.assertEqual(run["full"],dict(accepted=107,rejected=22,archives=10,fixture=True,presets=5,
                                              migrations=2,singles=8,web=7,target=target))
            self.assertEqual(run["integrity"],dict(accepted=11,rejected=21,absentRoles=5,fixture=True,
                                                   staleSelectionRefused=True,target=target))
            self.assertEqual(set(run["screenshots"]),{"gui31","gui32","gui33","gui34"})
            self.assertTrue(all(map(sha,[*run["screenshots"].values(),run["ctestSha256"],run["liteStepsSha256"]])))

    def test_lite(self):
        lite=self.evidence["lite"]
        self.assertEqual(self.evidence["transport"],"isolated-loopback-test")
        self.assertEqual((lite["steps"],lite["requests"],lite["verifyRequests"]),(32,87,76))
        self.assertEqual([(x["action"],x["selection"],x["requests"]) for x in lite["operations"]],[
            ("install","reading",["common","course","portal","publications"]),
            ("change","course,control",["console","control"]),
            ("change","reading",[]),("change","course,control",[]),
            ("update",None,["common","console","control","course","portal"])])
        self.assertEqual(sum(len(x["requests"]) for x in lite["operations"])+lite["verifyRequests"],lite["requests"])

    def test_physical_subset_and_reopening(self):
        for name,run in self.evidence["native"].items():
            ref=self.reference["trials"][name]["report"]
            trial=run["trial"]
            self.assertEqual(digest(document(trial)),run["verifiedSha256"])
            self.assertTrue(trial["fixture"] and trial["preserved"])
            self.assertFalse(trial["releaseAuthorized"] or trial["cleanSystem"])
            self.assertEqual((trial["archive"],trial["sourceLayout"],trial["version"],trial["target"]),
                             (ref["archive"],ref["layout"],ref["version"],ref["target"]))
            self.assertTrue(sha(trial["fixturePin"]) and sha(trial["setup"]))
            self.assertNotEqual(trial["fixturePin"],trial["sourceLayout"])
            counts=trial["counts"]
            self.assertEqual(counts["desktop"],ref["files"])
            self.assertEqual(counts["desktop"],counts["restored"])
            self.assertEqual(counts["console"],self.reference["packages"][name]["counts"]["console"])
            self.assertEqual(trial["removed"],counts["desktop"]+counts["console"])
            initial,console,restored=trial["slots"]
            self.assertEqual(initial,restored)
            self.assertNotEqual(initial,console)
            for record in trial["slots"]:
                self.assertTrue(sha(record[:-1]) and record.endswith("b"))
            steps=self.evidence["realSelections"]
            self.assertEqual(steps,["desktop","console","restored"])
            self.assertEqual(trial["runs"],{k:ref["runs"]["01"] for k in steps})
            self.assertEqual([label for label,exitcode,out,err in trial["calls"]
                              if exitcode==0 and sha(out) and sha(err)],
                             [k+ending for k in steps for ending in ("","-open","-run","-check")]+["remove"])


if __name__=="__main__":
    unittest.main()
