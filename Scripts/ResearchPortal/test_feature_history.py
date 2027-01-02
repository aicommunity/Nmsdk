"""Verify the frozen pre-acceptance ledger and rejection of incorrect parent and pin records."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import feature_history as ledger


class HistoryTests(unittest.TestCase):
    def test_recorded_history(self):
        record = json.loads((ledger.ROOT / "Docs/ResearchPortal/FeatureHistory.json").read_bytes())
        self.assertEqual(ledger.audit(ledger.ROOT, record), record)
        self.assertEqual(sum(map(len, record["merges"].values())), 255)
        self.assertEqual(sum(map(len, record["gitlinks"].values())), 51)

    def test_parallel_task(self):
        graph = "m2 m1 t2\nm1 base t1\nt1 base\nt2 base"
        refs = "t1 refs/heads/task/one\nt2 refs/heads/task/two"
        with patch.object(ledger, "git", side_effect=[graph, refs, "m1\nm2"]):
            first, second = ledger.history(Path("."), "base", "m2")
        self.assertEqual(second, dict(task="task/two", start="base", target=first["result"],
                                      source="t2", result="m2", commits=1))

    def test_reject_bad_transitions(self):
        for graph in ("m t base\nt base", "m base t extra\nt base", "m base", "m base t\nt other"):
            with self.subTest(graph=graph), patch.object(ledger, "git", side_effect=[
                    graph, "t refs/heads/task/one", "m"]), self.assertRaises(ValueError):
                ledger.history(Path("."), "base", "m")

    def test_reject_skipped_submodule_merge(self):
        changes = "@m\n:160000 160000 base final M\tBin"
        with patch.object(ledger, "git", return_value=changes), self.assertRaisesRegex(ValueError, "out-of-order"):
            ledger.transitions(Path("."), "start", "m", {"Bin": "base"},
                               {".": [{"result": "m"}], "Bin": [{"result": "middle"}, {"result": "final"}]})
