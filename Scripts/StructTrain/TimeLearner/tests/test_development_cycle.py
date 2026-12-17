import unittest
from unittest.mock import patch
from types import SimpleNamespace

from Scripts.StructTrain.TimeLearner import development_cycle as cycle
from Scripts.StructTrain.TimeLearner import run_development_cycle as native


class CycleTests(unittest.TestCase):
    def test_coupled_final_rises(self):
        fit = cycle.axonal([20, 210, 461, 520], 2.1598832842500046, .019279869369902336)
        self.assertEqual(fit["delays"], [553, 363, 113, 40])

    def test_equal_panel(self):
        rows = cycle.panel([20, 187, 353, 520])
        self.assertEqual(len(set(rows)), 7)
        self.assertEqual(rows[-2:], ((20, 186, 352, 520), (20, 60, 207, 520)))
        for row in rows:
            self.assertEqual(native.window.decode(cycle.stimulus(row)).ticks, row)

    def test_short_final_interval(self):
        for k in (459, 460, 461, 479):
            rows = cycle.panel((20, 210, k, 520))
            self.assertEqual(rows[-1], (20, 60, max(100, 560-k), 520))
            self.assertEqual(len(set(rows)), 7)
            for row in rows:
                native.window.decode(cycle.stimulus(row))

    def test_invalid_controls(self):
        for row in [(20, 60, 353, 520), (20, 187, 227, 520), (20, 188, 351, 521)]:
            with self.assertRaises(ValueError):
                cycle.panel(row)

    def test_axonal_transfer(self):
        request = cycle.axonal([20, 372, 446, 520], 2.1598832842500046, .019279869369902336)
        self.assertEqual(request["delays"], [554, 202, 118, 40])
        self.assertAlmostEqual(request["threshold"], .05827717104324556, places=13)

    def test_third_packet(self):
        request = cycle.axonal([20, 282, 446, 520], 2.1598832842500046, .019279869369902336)
        self.assertEqual(request["delays"], [549, 287, 124, 40])
        self.assertAlmostEqual(request["threshold"], .05792405304996605, places=13)

    def test_single_middle_contact(self):
        layout = cycle.region.Layout(60, 19, 49081915, .005987178807140473, -.008874394027551817)
        target, *controls = cycle.panel([20, 282, 446, 520])
        tip, level = cycle.tr.train_dendritic(layout, target, controls[-1], controls[:-1],
                                             545, middle_contacts=1)
        self.assertEqual(tip, 64441232)
        self.assertAlmostEqual(level, .14019396152986105, places=13)

    def test_aliased_second_rise(self):
        r = cycle.axonal([20, 94, 258, 520], 2.1598832842500046, .019279869369902336)
        self.assertAlmostEqual(r["turn_on"], .02014411093132904, places=14)
        self.assertEqual(r["delays"], [540, 456, 301, 40])
        self.assertAlmostEqual(r["threshold"], .05792673595340831, places=13)

    def test_moving_peak(self):
        layout = cycle.region.Layout(60, 19, 49081915, .005987178807140473, -.008874394027551817)
        target, *controls = cycle.panel([20, 282, 446, 520])
        tip, level = cycle.moving_prefix(layout, target, controls, 545, 64441232,
                                         .14019396152986105, 1)
        self.assertEqual(tip, 63037111)
        self.assertAlmostEqual(level, .14075122888648212, places=13)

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
