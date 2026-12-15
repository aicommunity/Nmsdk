import unittest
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
