import unittest
from unittest.mock import patch
from types import SimpleNamespace

from Scripts.StructTrain.TimeLearner import development_cycle as cycle
from Scripts.StructTrain.TimeLearner import run_development_cycle as native


class CycleTests(unittest.TestCase):
    def test_equal_panel(self):
        rows = cycle.panel([20, 187, 353, 520])
        self.assertEqual(len(set(rows)), 7)
        self.assertEqual(rows[-2:], ((20, 186, 352, 520), (20, 60, 207, 520)))
        for row in rows:
            self.assertEqual(native.window.decode(cycle.stimulus(row)).ticks, row)

    def test_invalid_controls(self):
        for row in [(20, 60, 353, 520), (20, 187, 227, 520), (20, 188, 351, 521)]:
            with self.assertRaises(ValueError):
                cycle.panel(row)

    def test_axonal_transfer(self):
        request = cycle.axonal([20, 372, 446, 520], 2.1598832842500046, .019279869369902336)
        self.assertEqual(request["delays"], [554, 202, 118, 40])
        self.assertAlmostEqual(request["threshold"], .05827717104324556, places=13)

    def test_reject_unsupported(self):
        with patch.object(cycle.choice, "fit_development",
                          return_value=SimpleNamespace(decision=None)):
            with self.assertRaisesRegex(ValueError, "unsupported"):
                cycle.dendritic([20, 187, 353, 520], {}, "development/check", None)

    def test_export_binds_threshold(self):
        model = dict(implementation_id="development")
        a = native.export_job(model, .1)
        b = native.export_job(model, .2)
        self.assertNotEqual(a["sha256"], b["sha256"])
        self.assertNotIn("threshold", model)


if __name__ == "__main__":
    unittest.main()
