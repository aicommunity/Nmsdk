"""Check the cost trial design and independently recompute the reported medians."""
import base64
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
    from fig5_plots import recorder_off, verify_pause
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

    def test_pause_resume_checks_intermediate_values_and_clock(self):
        rows = [(k/8000, (k+1)/8000, k, 0, -1, -k, 0, -1, 1) for k in range(3200)]

        def chart(count):
            return dict(xMin=0, xMax=.4, yMin=-3200, yMax=3200, series=[
                dict(source=name, property="Output", row=0, column=0,
                     samples=[[r[0], r[col]] for r in rows[:count]])
                for name, col in (("IaF", 5), ("CSNM", 2))])

        logs = {}
        for name, start, end in (("CSNM", 2, 5), ("IaF", 5, 8), ("PGenerator", 8, 9)):
            body = "".join(" ".join(map(str, (k, r[0], *r[start:end]))) + "\n" for k, r in enumerate(rows))
            logs[name + ".Output.txt"] = base64.b64encode(body.encode()).decode()
        trial = dict(requested=1000, stopped=1001, remaining=2198, pauseUs=500, logs=logs,
                     pausedGraph=chart(1001), stepGraph=chart(1002), graph=chart(3200))
        report = dict(test="watch-fig5-pause", evidence=[trial])
        self.assertEqual(verify_pause(report, rows)["logs"]["rows"], 3200)
        for key, value in (("remaining", 2199), ("requested", 1002), ("stepGraph", chart(1001)),
                           ("pausedGraph", chart(1002)), ("graph", chart(3199))):
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_pause(dict(report, evidence=[dict(trial, **{key: value})]), rows)
        trial["stepGraph"]["series"][1]["samples"][-1][1] += 1
        with self.assertRaisesRegex(ValueError, "stepGraph: changed CSNM"):
            verify_pause(report, rows)

    def test_pause_reports(self):
        reports = json.loads((ROOT / "Docs/ResearchPortal/PauseResume.json").read_bytes())
        self.assertEqual([r["platform"] for r in reports], ["win32", "linux"])
        self.assertNotEqual(reports[0]["driver"], reports[1]["driver"])
        for r in reports:
            self.assertEqual((r["segments"], r["trace"], r["files"]), (2, TRACES[2], NESTED_SNAPSHOTS[2]))
            n = r["stopped"]
            self.assertTrue(1000 <= r["requested"] <= n < 2400 and r["pauseUs"] > 0)
            self.assertEqual(n + 1 + r["remaining"], r["ticks"])
            self.assertEqual(set(r["curves"]), {f"{name}-{count}" for name in ("IaF", "CSNM")
                                               for count in (n, n + 1, 3200)})
            logs = r["logs"]
            self.assertEqual((logs["rows"], logs["columns"], logs["trace"]), (3200, 9, TRACES[2]))
            self.assertEqual(logs["errors"], [0] * 9)
            self.assertEqual(logs["maxError"], 0)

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
