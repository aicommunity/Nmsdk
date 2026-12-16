import unittest
from unittest.mock import patch
from dataclasses import replace

from .. import dendr_region_design as design


class RegionDesignTest(unittest.TestCase):
    def setUp(self):
        self.base = design.Layout(110, 63, 62000000)

    def test_bad_packet(self):
        for packet in [[20, 92, 253, 520], (20, 41, 253, 520),
                       (20, 92, 92, 520), (0, 92, 253, 520), (20, 92., 253, 520)]:
            with self.assertRaises(ValueError):
                design._packets(packet)

    def test_comparisons(self):
        center = (20, 100, 270, 520)
        values = design._packets(center)
        self.assertEqual(len(set(values)), 5)
        for foil in values[1:]:
            self.assertEqual(sum(abs(a - b) for a, b in zip(center, foil)), 1)

    def test_region_limits(self):
        design._validate_layout(replace(self.base, length=102, middle=.02, distal=-.04),
                                self.base)
        for args in (dict(middle=.02001), dict(distal=-.0401), dict(site=64),
                     dict(resistance=56000000), dict(length=101), dict(middle=float('nan'))):
            with self.assertRaises(ValueError):
                design._validate_layout(replace(self.base, **args), self.base)

    def test_split_only_when_projecting_third_exceeds_budget(self):
        original = (-.0034, .001, .002, -.001)
        def shifted(length, indices):
            self.assertEqual(length, 106)
            return tuple(.001 for _ in indices)
        def plan(b):
            return design._position(self.base, original, lambda *_: (-.0024, b), shifted)
        self.assertEqual(plan(-.0005), (106, False))
        self.assertEqual(plan(-.00099), (106, True))
        with self.assertRaises(ValueError):
            plan(-.0011)

    def test_no_second_step(self):
        with self.assertRaises(ValueError):
            design._position(self.base, (-.01, .1, .1, -.02),
                             lambda *_: (-.009, -.019), lambda *_: self.fail())
        with self.assertRaises(ValueError):
            design._position(self.base, (-.002, .1, .1, -.02),
                             lambda *_: (-.001, -.019), lambda *_: (-.01,))

    def test_local_amplitude_and_peak(self):
        y = [0., .3, 0., 0., .2, 0., 0., 0., 0., 0.]
        self.assertEqual(design._check_path(y, 4, 5, .2), 0.)
        with self.assertRaises(ValueError):
            design._check_path(y, 4, 5, .20002)
        with self.assertRaises(ValueError):
            design._check_path(y, 4, 7, .2)
        y[5] = .2
        with self.assertRaises(ValueError):
            design._check_path(y, 4, 5, .2)

    def test_threshold_uses_worst_foil_and_early_peak(self):
        rows = [[0., .25, .4, .3]] + [[0., .2, .2, 0.]] * 4
        gap, threshold = design._threshold(rows, 2, 2)
        self.assertAlmostEqual(gap, .15)
        self.assertAlmostEqual(threshold, .325)
        for x in (.4, .4 - 5.e-10, .45):
            with self.assertRaises(ValueError):
                design._threshold(rows[:-1] + [[0., .1, .1, x]], 2, 2)
        with self.assertRaises(ValueError):
            design._threshold(rows, 1, 2)

    def test_polygon_margin(self):
        planes = [(1., 1., 0.), (1., -1., 0.)]
        self.assertTrue(design._clip(planes, .995, -.02, .02))
        self.assertFalse(design._clip(planes, 1.01, -.02, .02))


    def test_refine_requires_explicit_boolean(self):
        for value in (1, "false", None):
            with self.assertRaisesRegex(ValueError, "boolean"):
                design.propose({}, (), refine=value)
            with self.assertRaisesRegex(ValueError, "boolean"):
                design.propose({}, (), resolve_conflict=value)

    def test_conflict_requires_opt_in_and_only_one_neighbour(self):
        gaps = (.01, .01, -.00002, -.00001)
        calls = []

        def step(length, indices):
            calls.append((length, indices))
            return -.00004, .00001

        with self.assertRaisesRegex(ValueError, "inward step"):
            design._position(self.base, gaps, step, lambda *_: self.fail())
        calls.clear()
        answer = design._position(self.base, gaps, step, lambda *_: self.fail(),
                                  resolve_conflict=True)
        self.assertEqual(answer, (self.base.length, True))
        self.assertEqual(calls, [(109, (2, 3))])

    def test_no_conflict_for_one_pulse_or_unresolved_slope(self):
        for gaps, first in [
                ((-.002, .1, -.002, .1), (-.003, .001)),
                ((-.002, -.002, .1, .1), (-.002 - 1.e-10, .001)),
                ((-.002, -.002, .1, .1), (-.003, -.003))]:
            with self.subTest(gaps=gaps, first=first), self.assertRaises(ValueError):
                design._position(self.base, gaps, lambda *_: first, lambda *_: self.fail(),
                                 resolve_conflict=True)

    def test_peak_change_requires_exact_anchor_and_amplitude(self):
        step = dict(tick=545, value=.2)
        self.assertEqual(design._checked_tick(546, step, 545, .2, True), 545)
        self.assertEqual(design._checked_tick(544, step, 545, .2, True), 545)
        self.assertEqual(design._checked_tick(545, step, 546, .2, False), 545)
        for predicted, anchor, ref, enabled in [
                (546, 545, .2, False), (547, 545, .2, True),
                (546, 546, .2, True), (546, 545, .20002, True)]:
            with self.assertRaisesRegex(ValueError, "middle peak moved"):
                design._checked_tick(predicted, step, anchor, ref, enabled)

    def test_local_derivatives_after_rescaling(self):
        # A short cable suffices to check both capacitance columns and the
        # conductance derivative independently of the optimisation.
        model = design.Layout(5, 3, 50000000, -.015, .034)
        packet = (20, 85, 235, 520)
        y, middle, distal, gain = design._trace((model, packet, False, True))
        self.assertEqual(y, design._trace((model, packet, False, False))[0])
        for attr, slope in (("middle", middle), ("distal", distal), ("resistance", gain)):
            step = 500 if attr == "resistance" else 1.e-5
            values = []
            for sign in (-1, 1):
                m = replace(model, **{attr: getattr(model, attr) + sign * step})
                values.append(design._trace((m, packet, False, False))[0])
            den = -2. * step / model.resistance if attr == "resistance" else 2. * step
            error = max(abs((b - a) / den - r) for a, b, r in zip(*values, slope))
            self.assertLess(error, 4.e-10)
            self.assertGreater(max(map(abs, slope)), 1.e-5)

    def test_local_radius(self):
        planes = [(1., 0., 1.)]
        self.assertTrue(design._clip(planes, 1.002, -.001, .001))
        self.assertFalse(design._clip(planes, 1.002, -.001, .001, .001))

    def test_no_optional_run_without_predicted_benefit(self):
        initial = design.Decision(self.base, self.base, "coupled", 5, 5,
                                  0., .1, .35, .105, None)
        def trial(state):
            return design._refine(state, (), 5, .2, 4, lambda *_: self.fail())
        self.assertIs(trial(initial), initial)
        update = replace(initial, linear_gap=.2)
        with patch.object(design, "_two_regions", return_value=((0., 0., 0.), .109, 5, None)):
            self.assertIs(trial(update), update)
        with patch.object(design, "_two_regions", side_effect=ValueError("infeasible")):
            self.assertIs(trial(update), update)

    def test_one_finite_check_and_rollback(self):
        initial = design.Decision(self.base, self.base, "coupled", 5, 5,
                                  0., .1, .35, .2, None)
        for peak, accepted in ((.291, False), (.28, True), (.401, False)):
            calls = []
            def run(model, indices):
                calls.append(model)
                return [([0.] * 5 + [x] + [0.] * 4,)
                        for x in [.4, peak, .25, .26, .27, .2]]
            with patch.object(design, "_two_regions",
                              return_value=((.0001, .0002, .0001), .12, 5, None)):
                result = design._refine(initial, (), 5, .2, 4, run)
            self.assertEqual(len(calls), 1)
            if accepted:
                self.assertEqual(result.selected, calls[0])
                self.assertAlmostEqual(result.gap, .12)
                self.assertEqual(result.mode, "coupled_refined")
            else:
                self.assertIs(result, initial)
