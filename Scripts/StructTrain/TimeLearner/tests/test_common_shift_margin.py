import unittest

from ..common_shift_margin import assess


class ShiftMarginTest(unittest.TestCase):
    def setUp(self):
        self.target = (20, 187, 353, 520)
        self.panel = [((20, 190+i, 353, 520), .4) for i in range(8)]
        self.panel += [((20, 80+i, 250, 520), .25) for i in range(8)]
        self.shifts = [((20, a, b, 520), x) for a, b, x in (
            (186, 353, .7), (188, 353, .69), (187, 352, .5), (187, 354, .55))]

    def check(self, **kw):
        opts = dict(early=.3, late=.8, fixed=.75, panel=self.panel, shifts=self.shifts)
        return assess(self.target, **dict(opts, **kw))

    def test_midpoint_loses_shifts_without_changing_fixed_threshold(self):
        r = self.check()
        self.assertAlmostEqual(r.midpoint, .6)
        self.assertAlmostEqual(r.midpoint_margin, -.1)
        self.assertAlmostEqual(r.fixed_margin, .05)
        self.assertEqual(r.limiting, (self.shifts[0][0],))
        self.assertTrue(r.fixed_separates)
        self.assertFalse(r.midpoint_separates)
        self.assertEqual(r, self.check(panel=reversed(self.panel), shifts=reversed(self.shifts)))

    def test_early_bound_and_fixed_threshold_above_target(self):
        r = self.check(early=.72, fixed=.85)
        self.assertEqual(r.lower, .72)
        self.assertTrue(r.midpoint_separates)
        self.assertFalse(r.fixed_separates)

    def test_no_resolved_panel_interval(self):
        for early in (.81, .8, .8 - 7.e-10):
            with self.assertRaisesRegex(ValueError, "panel gap"):
                self.check(early=early)

    def test_equality_and_unresolved_tie(self):
        self.shifts[1] = (self.shifts[1][0], .7 - 2.e-10)
        r = self.check(fixed=.7)
        self.assertFalse(r.fixed_separates)
        self.assertEqual(len(r.limiting), 2)
        self.assertFalse(self.check(fixed=.7 + 3.e-10).fixed_separates)
        self.assertTrue(self.check(fixed=.7 + 5.e-10).fixed_separates)

    def test_overlap_must_be_consistent(self):
        self.panel[1] = self.shifts[0]
        self.assertTrue(self.check().midpoint_separates)
        self.panel[1] = (self.shifts[0][0], .6)
        with self.assertRaisesRegex(ValueError, "overlap"):
            self.check()

    def test_invalid_peaks_and_thresholds(self):
        for x in (True, float("nan"), float("inf"), -.5, 1.):
            with self.assertRaises(ValueError):
                self.check(shifts=self.shifts[:3] + [(self.shifts[3][0], x)])
        for x in (True, float("nan"), 0., 1.1):
            with self.assertRaises(ValueError):
                self.check(fixed=x)

    def test_wrong_roster_or_shift(self):
        for replacement in (self.panel[2], (self.target, .4),
                            ((21, 187, 353, 521), .4), ((20, 80, 267, 520), .4)):
            with self.assertRaises(ValueError):
                self.check(panel=[replacement] + self.panel[1:])
        for ticks in ((20, 189, 353, 520), (20, 187, 354, 520),
                      (20, 22, 353, 520), (20, 186., 353, 520)):
            with self.assertRaises(ValueError):
                self.check(shifts=[(ticks, .4)] + self.shifts[1:])
        with self.assertRaises(ValueError):
            self.check(panel=self.panel[:-1])
        with self.assertRaises(ValueError):
            self.check(shifts=self.shifts[:-1])
