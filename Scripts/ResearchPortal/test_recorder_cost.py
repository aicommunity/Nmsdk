"""Check the cost trial design and independently recompute the reported medians."""
import json
from pathlib import Path
from statistics import median
import sys
import unittest

from network_shared import NESTED_SNAPSHOTS, TRACES
from test_network_shared import variant_bytes

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Scripts/StructuralTraining"))
try:
    from fig5_plots import recorder_off
finally:
    sys.path.pop(0)


class RecorderCost(unittest.TestCase):
    def test_only_recorder_activity_changes(self):
        for name, original in variant_bytes(2, nested=True).items():
            if name.startswith("Data/"):
                changed = recorder_off(original)
                self.assertEqual(len(original), len(changed))
                diff = [i for i, (a, b) in enumerate(zip(original, changed)) if a != b]
                i, = diff
                self.assertLess(original.index(b"<Recorder "), i)
                self.assertLess(i, original.index(b"</Recorder>"))
                self.assertEqual((original[i:i+1], changed[i:i+1]), (b"1", b"0"))
                for bad in (changed, original + original, original.replace(b"<Recorder ", b"<Other ")):
                    with self.assertRaises(ValueError):
                        recorder_off(bad)

    def test_paired_runs(self):
        reports = json.loads((ROOT / "Docs/ResearchPortal/RecorderCost.json").read_bytes())
        self.assertEqual([r["platform"] for r in reports], ["win32", "linux"])
        self.assertNotEqual(reports[0]["driver"], reports[1]["driver"])
        for r in reports:
            self.assertEqual((r["segments"], r["ticks"], r["trace"], r["files"]),
                             (2, 3200, TRACES[2], NESTED_SNAPSHOTS[2]))
            self.assertEqual([t["enabled"] for t in r["trials"]], [True, False, False, True, True, False])
            for t in r["trials"]:
                self.assertEqual(t["time"], .4)
                self.assertTrue(0 < t["firstProgressUs"] <= t["completedUs"])
                self.assertGreater(t["renderUs"], 0)
                self.assertGreater(t["peakBytes"], 0)
                self.assertEqual(t["IaF"], "0814287ecab920bcb1e46242e2b0af39c8f936ee74b40b4ef30d0d03bd45fd11")
                self.assertEqual(t["CSNM"], "ce3803284e834d02e45fd3d42ccb0dcdb0a7d902ffd2621dd351845a43b76120")
                logs = t["logs"]
                self.assertEqual(set(logs), {"CSNM.Output.txt", "IaF.Output.txt", "PGenerator.Output.txt"}
                                 if t["enabled"] else set())
                self.assertTrue(all(v["rows"] == 3200 and v["bytes"] > 0 for v in logs.values()))
                self.assertEqual(t["logBytes"], sum(v["bytes"] for v in logs.values()))
            for state, key in [(True, "on"), (False, "off")]:
                self.assertEqual(r["medians"][key],
                                 {k: median(t[k] for t in r["trials"] if t["enabled"] == state)
                                  for k in ("firstProgressUs", "completedUs", "renderUs", "peakBytes", "logBytes")})
