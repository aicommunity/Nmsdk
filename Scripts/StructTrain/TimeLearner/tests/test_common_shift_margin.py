from dataclasses import replace
import unittest

from ..common_shift_margin import (DevelopmentPanel, DevelopmentResponse,
                                   assess, assess_pair, recorded_crossing, recorded_interval)
from ..common_temporal_comparison import END, HZ, WIDTH, Trace, digest, packet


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


class DevelopmentPanelTest(unittest.TestCase):
    def setUp(self):
        self.target = (20, 187, 353, 520)
        self.near = tuple((20, 190+i, 353, 520) for i in range(8))
        self.far = tuple((20, 80+i, 250, 520) for i in range(8))
        self.controls = ((20, 188, 352, 520), (20, 60, 207, 520))
        self.panel = DevelopmentPanel(self.target, self.near + self.far, self.controls)
        rows = tuple((t, .4) for t in self.panel.original)
        rows += tuple((t, .7) for t in self.panel.shifts)
        rows += ((self.controls[0], .72), (self.controls[1], .1))
        self.d = DevelopmentResponse("dendrite", self.panel.fingerprint, self.target,
                                     .3, .8, .77, rows)
        self.a = replace(self.d, method="axone", peaks=rows[::-1])

    def check(self, **kw):
        return assess_pair(self.panel, **dict(dict(dendrite=self.d, axone=self.a), **kw))

    def test_choice_precedes_response(self):
        expected = tuple((20, a, b, 520) for a, b in
                         ((186, 353), (187, 352), (187, 354), (188, 353)))
        self.assertEqual(self.panel.modified, self.near[:4] + expected + self.far)
        self.assertEqual(self.panel.removed, self.near[4:])
        self.assertEqual(len(set(self.panel.original) & set(self.panel.modified)), 12)
        for group in (self.near[::-1] + self.far, self.near + self.far[::-1]):
            changed = replace(self.panel, original=group)
            self.assertNotEqual(changed.fingerprint, self.panel.fingerprint)
            with self.assertRaisesRegex(ValueError, "binding"):
                assess_pair(changed, dendrite=self.d, axone=self.a)

    def test_comparison_uses_one_peak_per_input(self):
        pair = self.check()
        self.assertEqual(pair["dendrite"], pair["axone"])
        before, after = pair["axone"].original, pair["axone"].modified
        self.assertEqual((before.shift_crossings, after.shift_crossings), (4, 0))
        self.assertEqual((before.original_crossings, after.original_crossings), (0, 0))
        self.assertAlmostEqual(before.level.midpoint, .6)
        self.assertAlmostEqual(after.level.midpoint, .75)
        self.assertAlmostEqual(after.minimum_margin, .03)
        self.assertFalse(before.separates)
        self.assertTrue(after.separates)
        self.assertAlmostEqual(after.removed_margin, .35)

    def test_controls_cannot_set_threshold_or_be_ignored(self):
        changed = self.d.peaks[:-1] + ((self.controls[1], .78),)
        after = self.check(dendrite=replace(self.d, peaks=changed))["dendrite"].modified
        self.assertAlmostEqual(after.level.midpoint, .75)
        self.assertAlmostEqual(after.control_margins[1], -.03)
        self.assertTrue(after.level.midpoint_separates)
        self.assertFalse(after.separates)

    def test_omitted_rows_are_still_checked(self):
        rows = list(self.d.peaks)
        rows[6] = (self.near[6], .79)
        result = self.check(dendrite=replace(self.d, peaks=tuple(rows)))["dendrite"]
        self.assertAlmostEqual(result.original.level.midpoint, .795)
        self.assertAlmostEqual(result.modified.level.midpoint, .75)
        self.assertEqual(result.modified.original_crossings, 1)
        self.assertAlmostEqual(result.modified.removed_margin, -.04)
        self.assertFalse(result.modified.separates)

    def test_invalid_spacing_refuses_the_whole_selection(self):
        for center in ((20, 60, 258, 520), (20, 218, 258, 520), (20, 187, 480, 520)):
            near = tuple((20, center[1] + i, center[2] + i, 520) for i in range(2, 10))
            if center[2] == 480:
                near = tuple((20, center[1] + i, 480, 520) for i in range(2, 10))
            with self.subTest(center=center), self.assertRaisesRegex(ValueError, "input grid"):
                far = tuple((20, 125+i, 340, 520) for i in range(8))
                DevelopmentPanel(center, near + far)

    def test_generation_order_and_role_collisions(self):
        for group in (self.far + self.near, list(self.panel.original), self.near,
                      (self.near[1],) + self.panel.original[1:],
                      (self.panel.shifts[1],) + self.panel.original[1:]):
            with self.assertRaises(ValueError):
                replace(self.panel, original=group)
        for row in (self.target, self.far[2], self.near[7], self.panel.shifts[0],
                    self.controls[0], (21, 189, 353, 521), (20, 188., 353, 520)):
            with self.assertRaises(ValueError):
                replace(self.panel, controls=self.controls + (row,))

    def test_mismatch_and_unresolved_measurement_refused(self):
        rows = self.d.peaks
        for changes in (dict(center=self.controls[0]), dict(method="axone"),
                        dict(fingerprint="0"*64), dict(peaks=rows[:-1]),
                        dict(peaks=rows[1:] + (rows[1],)),
                        dict(peaks=(((20, 69, 248, 520), .4),) + rows[1:]),
                        dict(peaks=rows[:-1] + ((self.controls[1], .75 - 1.e-10),)),
                        dict(peaks=rows[:-1] + ((self.controls[1], float("nan")),))):
            with self.assertRaises(ValueError):
                self.check(dendrite=replace(self.d, **changes))
        with self.assertRaises(ValueError):
            self.check(axone=self.d)

    def test_early_target_can_limit_both_panels(self):
        plan = replace(self.panel, controls=())

        def bind(row):
            return replace(row, early=.77, fingerprint=plan.fingerprint,
                           peaks=tuple(r for r in row.peaks if r[0] not in self.controls))

        result = assess_pair(plan, dendrite=bind(self.d), axone=bind(self.a))
        for change in result.values():
            self.assertEqual(change.original, change.modified)
            self.assertAlmostEqual(change.modified.level.midpoint, .785)
            self.assertEqual(change.modified.control_margins, ())


class RecordedPanelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        near = tuple((20, 190+i, 353, 520) for i in range(8))
        far = tuple((20, 80+i, 250, 520) for i in range(8))
        cls.plan = DevelopmentPanel((20, 187, 353, 520), near + far)
        cls.graph = digest("receiver")
        time = tuple(t/HZ for t in range(END+1))
        quiet = (0.,)*(END+1)
        cls.rows = []
        for slot, times in enumerate((cls.plan.center,) + cls.plan.modified):
            source = list(quiet)
            for k in times:
                source[k:k+WIDTH] = [1.]*WIDTH
            potential = list(quiet)
            if slot == 0:
                potential[519:522] = [.2, .5, .75]
            elif slot == 8:
                potential[400] = .25
            else:
                potential[601] = .1
            cls.rows.append(Trace(slot, digest(["run", slot]), digest(["file", slot]),
                                  cls.graph, 1., packet(times).isi, time, tuple(source),
                                  quiet, tuple(potential)))

    def measure(self, rows, **overrides):
        args = dict(fingerprint=self.plan.fingerprint, graph=self.graph)
        return recorded_interval(self.plan, traces=rows, **dict(args, **overrides))

    def test_midpoint_and_first_crossing(self):
        r = self.measure(reversed(self.rows))
        self.assertEqual(self.measure(self.rows), r)
        self.assertEqual((r.early, r.lower, r.upper, r.midpoint), (.2, .25, .75, .5))
        self.assertEqual((r.limiting_slots, r.crossing), ((8,), 520))
        self.assertEqual(r.recordings, tuple(x.recording for x in self.rows))

    def test_early_target_can_limit_the_gap(self):
        y = list(self.rows[0].potential)
        y[519] = .4
        r = self.measure([replace(self.rows[0], potential=tuple(y))]+self.rows[1:])
        self.assertEqual((r.limiting_slots, r.lower, r.crossing), ((0,), .4, 521))

    def test_missing_repeated_or_misplaced(self):
        for rows in (self.rows[:-1], self.rows + self.rows[:1],
                     [replace(self.rows[0], slot=3)]+self.rows[1:]):
            with self.assertRaises(ValueError):
                self.measure(rows)
        for key in ("run", "recording"):
            row = replace(self.rows[0], **{key: getattr(self.rows[1], key)})
            with self.assertRaisesRegex(ValueError, "reused development"):
                self.measure([row]+self.rows[1:])

    def test_binding_and_silent_reference(self):
        for key in ("fingerprint", "graph"):
            with self.assertRaises(ValueError):
                self.measure(self.rows, **{key: digest("different")})
        row = self.rows[0]
        for changes in (dict(output=(1.,)+row.output[1:]), dict(threshold=.5),
                        dict(source=self.rows[1].source), dict(time=row.time[:-1])):
            with self.assertRaises(ValueError):
                self.measure([replace(row, **changes)]+self.rows[1:])

    def test_no_resolved_gap_or_saturated_trace(self):
        for upper in (.23, .25 + 7.e-10, 1.):
            y = list(self.rows[0].potential)
            y[520:522] = [upper, upper]
            with self.assertRaises(ValueError):
                self.measure([replace(self.rows[0], potential=tuple(y))]+self.rows[1:])

    def crossing(self, rows, roster=None, **changes):
        roster = roster or (self.plan.center,) + self.plan.modified
        fingerprint = digest([packet(t).identities()[0] for t in roster])
        args = dict(fingerprint=fingerprint, graph=self.graph)
        return recorded_crossing(roster, traces=rows, **dict(args, **changes))

    def test_equal_at_crossing_allows_no_upward_error(self):
        band = self.crossing(reversed(self.rows))
        self.assertEqual((band.lower, band.upper), (.25, .5))
        self.assertEqual(band.preceding_peak_tick, 519)
        self.assertEqual(band.relative_separation, .5)
        self.assertEqual(band.relative_timing, 0.)
        self.assertEqual(band.separation.crossing, 520)

    def test_timing_tightened_by_a_late_preceding_sample(self):
        potential = list(self.rows[0].potential)
        potential[520:523] = [.49, .6, .75]
        rows = [replace(self.rows[0], potential=tuple(potential))] + self.rows[1:]
        band = self.crossing(rows)
        self.assertEqual((band.separation.crossing, band.preceding_peak_tick), (521, 520))
        self.assertEqual((band.lower, band.upper), (.49, .6))
        self.assertAlmostEqual(band.relative_timing, .02)
        self.assertEqual(band.relative_separation, .5)

    def test_early_target_can_bind_both_ranges(self):
        potential = list(self.rows[0].potential)
        potential[519:522] = [.4, .75, .1]
        rows = [replace(self.rows[0], potential=tuple(potential))] + self.rows[1:]
        band = self.crossing(rows)
        self.assertEqual((band.lower, band.upper), (.4, .75))
        self.assertEqual(band.relative_separation, band.relative_timing)
        self.assertEqual(band.separation.limiting_slots, (0,))

    def test_only_the_ordered_released_roster_is_accepted(self):
        t = (self.plan.center,) + self.plan.modified
        for seq in (t[:-1], t[:6] + (t[5],) + t[7:],
                    t[:5] + tuple(reversed(t[5:9])) + t[9:],
                    t[:2] + t[1:2] + t[3:],
                    t[:1] + t[9:10] + t[2:9] + t[1:2] + t[10:]):
            with self.assertRaises(ValueError):
                self.crossing(self.rows, seq)
        with self.assertRaisesRegex(ValueError, "crossing fingerprint"):
            self.crossing(self.rows, fingerprint=self.plan.fingerprint)
        with self.assertRaisesRegex(ValueError, "reused development"):
            first = replace(self.rows[0], run=self.rows[1].run)
            self.crossing([first] + self.rows[1:])
