"""Check the boundary between the 0.0.0.24 trial payloads and finished media."""
import json
from pathlib import Path
import unittest

from component_payloads import PARTS
from layout import sha

DOC = Path(__file__).resolve().parents[1] / "Docs/ResearchPortal"


class SharedBuild(unittest.TestCase):
    def test_desktop_and_web_inputs(self):
        desktop = json.loads((DOC / "StandaloneBuild.json").read_bytes())
        shared = json.loads((DOC / "SharedBuild.json").read_bytes())
        self.assertEqual(shared["version"], desktop["version"])
        self.assertEqual(shared["source"], desktop["snapshot"])
        self.assertEqual(shared["missing"], ["developer"])
        self.assertIs(shared["complete"], False)
        self.assertIs(shared["releaseAuthorized"], False)
        self.assertEqual(set(shared["systems"]), {"windows", "linux"})
        self.assertEqual(shared["webResources"], 95)
        self.assertEqual(len(shared["webChanges"]), 17)
        self.assertEqual({n.split("/")[2] for n in shared["webChanges"]},
                         {"course", "publications", "control"})
        for system, record in shared["systems"].items():
            ref = desktop["systems"][system]["media"]
            self.assertEqual(record["standalone"], ref["archive"]["sha256"])
            self.assertEqual(set(record["parts"]), PARTS)
            self.assertTrue(sha(record["prepared"]))
            self.assertEqual(len(record["developerImages"]), 3)
            self.assertEqual(len(record["changedPrograms"]), 6)
            self.assertTrue(set(ref["programs"]) <= set(record["changedPrograms"]))
            for name, part in record["parts"].items():
                self.assertEqual(part["path"], "payload/" + name + ".zip")
                self.assertGreater(part["size"], 0)
                self.assertTrue(sha(part["sha256"]))
        for name in ("examples", "profiles", "course", "publications"):
            self.assertEqual(shared["systems"]["linux"]["parts"][name],
                             shared["systems"]["windows"]["parts"][name])
