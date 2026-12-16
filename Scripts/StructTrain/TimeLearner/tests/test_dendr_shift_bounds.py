"""Fixed-time differences checked against separate direct recurrences."""
from dataclasses import replace
import unittest
from unittest.mock import patch

from Scripts.StructTrain.TimeLearner import dendr_region_design as region
from Scripts.StructTrain.TimeLearner import dendr_shift_bounds as bounds


class ShiftBoundsTest(unittest.TestCase):
    layout = region.Layout(9, 5, 34000000, -.01, .025)
    center = (20, 382, 451, 520)

    def verify(self, layout, center, ticks, **kwargs):
        traces = [region._trace((layout, p, False, False), **kwargs)[0]
                  for p in region._packets(center)]
        for t in ticks:
            obs = bounds.estimate(layout, center, t, **kwargs)
            self.assertEqual(obs.tick, t)
            self.assertAlmostEqual(obs.target, traces[0][t], places=12)
            self.assertEqual([(r.pulse, r.offset) for r in obs.shifts],
                             [(1, -1), (2, 1), (1, 1), (2, -1)])
            for shift, trace in zip(obs.shifts, traces[1:]):
                lo, hi = shift.interval
                gap = traces[0][t] - trace[t]
                self.assertLessEqual(lo, gap)
                self.assertLessEqual(gap, hi)
                self.assertGreaterEqual(shift.remainder, 0.)
                if shift.sign:
                    self.assertGreater(gap * shift.sign, 0.)

    def test_extension_and_both_pulse_edges(self):
        self.verify(self.layout, self.center, (381, 382, 401, 402, 470, 487, 544),
                    tip=12, tip_resistance=15500000, middle_contacts=1)

    def test_adjacent_gates_and_paired_middle(self):
        self.verify(region.Layout(3, 2, 20000000, .02, -.04),
                    (20, 43, 65, 520), (64, 86, 101, 531), middle_contacts=2, tip=4)

    def test_no_access_to_measured_responses(self):
        with patch.object(region, '_trace', side_effect=AssertionError):
            obs = bounds.estimate(region.Layout(35, 18, 53684940), self.center, 544, tip=125)
        self.assertEqual(tuple(s.sign for s in obs.shifts), (1, 1, -1, -1))
        self.assertAlmostEqual(obs.target, .15571403462002065, places=12)
        self.assertTrue(all(0. < s.remainder < 1.e-7 for s in obs.shifts))
        self.assertAlmostEqual(obs.shifts[2].linear, -.00021975057747340514, places=13)

    def test_working_model_has_no_negative_bound_at_peak(self):
        good = region.Layout(57, 18, 50224903, -.0015669598134151353, -.00018602909844616834)
        obs = bounds.estimate(good, (20, 293, 451, 520), 545)
        for shift in obs.shifts:
            self.assertGreater(shift.interval[1], 0.)

    def test_neutral_prefix_and_unresolved_sign(self):
        obs = bounds.estimate(self.layout, self.center, 380)
        self.assertTrue(all(s.sign == 0 and s.linear == s.quadratic == 0. for s in obs.shifts))
        for value in (0., -4.e-10, 4.e-10):
            self.assertEqual(bounds.Shift(2, 1, value, 0., 0.).sign, 0)
        self.assertEqual(bounds.Shift(1, -1, 0., -1.e-3, 1.e-3).sign, 0)

    def test_reject_unsupported_inputs(self):
        for kw in (dict(tip=9), dict(tip=513), dict(tip=True), dict(tip_resistance=9000000),
                   dict(tip=10, tip_resistance=1), dict(middle_contacts=0),
                   dict(middle_contacts=True)):
            with self.assertRaises(ValueError):
                bounds.estimate(self.layout, self.center, 544, **kw)
        for t in (True, -1, 30001, 545.):
            with self.assertRaises(ValueError):
                bounds.estimate(self.layout, self.center, t)
        for bad in (None, replace(self.layout, middle=True), replace(self.layout, site=9),
                    replace(self.layout, distal=float('nan'))):
            with self.assertRaises(ValueError):
                bounds.estimate(bad, self.center, 544)
        with self.assertRaises(ValueError):
            bounds.estimate(self.layout, (20, 381, 401, 520), 544)
