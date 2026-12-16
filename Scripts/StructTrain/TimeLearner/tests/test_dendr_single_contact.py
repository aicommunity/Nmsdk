from unittest import TestCase
from unittest.mock import patch

from .. import dendr_region_design as region, dendr_single_contact as single


class SingleContactTest(TestCase):
    ticks = (20, 282, 446, 520)

    def test_move_requires_a_bound_for_the_late_third_input(self):
        def row(value, slope=0., distal=0., gain=0.):
            return tuple([0., 0., v] for v in (value, slope, distal, gain))
        base = [row(.3, 1., .1, -.2), row(.2), row(.34), row(.2), row(.2)]
        self.assertAlmostEqual(single._required_middle(base, 2, 0, 2),
                               .04 + region._EPS - .004 - .004)
        self.assertIsNone(single._required_middle(base, 2, 1, 2))
        self.assertIsNone(single._required_middle(base, 1, 0, 2))
        for index, replacement in [(0, row(.3, 0.)), (2, row(.32)), (3, row(.35))]:
            rows = list(base)
            rows[index] = replacement
            self.assertIsNone(single._required_middle(rows, 2, 0, 2))

    def test_one_outward_move_preserves_the_estimated_delay(self):
        start = region.Layout(57, 17, 51091720)
        site, middle = single._next_site(start, .035)
        self.assertEqual(site, 18)
        self.assertAlmostEqual(17 * (4 + 5 * middle), 16 * (4 + 5 * .035))
        for model, correction in [(region.Layout(18, 17, 51091720), .035),
                                  (start, .12), (start, float('nan'))]:
            with self.assertRaisesRegex(ValueError, "one section"):
                single._next_site(model, correction)

    def test_new_contact_cannot_silently_exceed_its_amplitude_budget(self):
        start = region.Layout(57, 17, 51091720)
        with (patch.object(region, '_signal', return_value=[0.] * 10),
              patch.object(region.cold.amplitude, "sensitivity",
                           return_value=([0.] * 4 + [.05] + [0.] * 5, [1.] * 10)) as derivative):
            with self.assertRaisesRegex(ValueError, "amplitude not resolved"):
                single._new_layout(start, .035, self.ticks, 4, .06)
            self.assertEqual(derivative.call_count, 4)

    def test_directed_peak_uses_the_time_of_the_limiting_shift(self):
        def row(tick, height, slope=0.):
            values = [0.] * 10
            values[tick] = height
            return values, [slope] * 10, [0.] * 10, [1.] * 10
        start = region.Layout(57, 18, 50638573, -.014)
        rows = [row(4, .3, 1.), row(4, .2), row(5, .31),
                row(4, .2), row(4, .2), row(5, .06)]
        with patch.object(region, "_two_regions", return_value=((.01, 0., 0.), .001, 6, None)) as fit:
            self.assertEqual(single._directed_step(rows, start, 4, .06)[2:], (6, 5))
            self.assertEqual(fit.call_args.args[1:4], (4, 5, 6))
            for i, bad in [(0, row(4, .3, -1.)), (1, row(4, .32)),
                           (2, row(4, .31)), (5, row(6, .06))]:
                other = list(rows)
                other[i] = bad
                with self.assertRaises(ValueError):
                    single._directed_step(other, start, 4, .06)
            fit.assert_called_once()

    @staticmethod
    def opposed_rows():
        def row(at, value, distal=0.):
            y = [0.] * 10
            y[at] = value
            return y, [0.] * 10, [distal] * 10, [0.] * 10
        return [row(4, .3), row(4, .2), row(5, .31, .4),
                row(4, .32, -.8), row(4, .2), row(5, .06)]

    def test_two_late_inputs_can_exclude_the_original_peak(self):
        rows = self.opposed_rows()
        self.assertTrue(single._opposed_late_shifts(rows, 4, 5, 4))
        for tick, isolated in [(3, 5), (4, 4), (4, 6)]:
            self.assertFalse(single._opposed_late_shifts(rows, tick, isolated, 4))

    def test_both_peak_locations_and_both_early_controls_are_required(self):
        for index, tick in [(1, 4), (2, 4), (3, 5), (4, 4)]:
            rows = self.opposed_rows()
            rows[index][0][tick] = .4
            self.assertFalse(single._opposed_late_shifts(rows, 4, 5, 4))
        for index, tick in [(2, 5), (3, 4)]:
            rows = self.opposed_rows()
            rows[index][0][tick] = .29
            self.assertFalse(single._opposed_late_shifts(rows, 4, 5, 4))

    def test_opposite_slopes_alone_do_not_exclude_a_solution(self):
        for column in (1, 3):
            rows = self.opposed_rows()
            rows[0][column][4] = 1.
            self.assertFalse(single._opposed_late_shifts(rows, 4, 5, 4))
        for slope in (0., -.1):
            rows = self.opposed_rows()
            rows[2][2][5] = slope
            self.assertFalse(single._opposed_late_shifts(rows, 4, 5, 4))

    def test_only_one_contact(self):
        for status, count in (("check", 2), ("check", 0), ("reject", 1)):
            with patch.object(region.cold, "propose", return_value=(
                    dict(status=status, count=count), ())):
                with self.assertRaisesRegex(ValueError, "one middle contact"):
                    single.propose({}, self.ticks)

    def test_legacy_pair_and_single_conductance(self):
        layout = region.Layout(4, 2, 40000000)
        task = (layout, self.ticks, False, True)
        with patch.object(region, "_signal", return_value=[0.] + [1.] * 20 + [0.] * 110):
            pair = region._trace(task)
            self.assertEqual(pair, region._trace(task, middle_contacts=2))
            one = region._trace(task, middle_contacts=1)
            self.assertLess(max(one[0]), max(pair[0]))
            # One contact at 40 MOhm conducts as much as two at 80 MOhm.
            other = (region.Layout(4, 2, 80000000), self.ticks, False, True)
            self.assertEqual(one, region._trace(other))

    def test_counts_are_exact(self):
        task = (region.Layout(4, 2, 40000000), self.ticks, True, False)
        for count in (None, 0, True, 1., 3):
            with self.assertRaisesRegex(ValueError, "middle contacts"):
                region._trace(task, middle_contacts=count)

    def correction(self, slope=1., foil=.2):
        model = region.Layout(60, 19, 50000000)
        def series(value):
            return [0.] * 4 + [value] + [0.] * 4
        ys = [series(.3)] + [series(foil) for _ in range(4)] + [series(.199)]
        gradients = [(None, None, None, series(0.)) for _ in range(5)]
        gradients.append((None, None, None, series(slope)))
        return single._correct(model, model, ys, gradients, 4, 4, 4, .2, 3)

    def test_one_step_and_rounding(self):
        self.assertEqual(self.correction().resistance, round(50000000 / 1.001))

    def test_invalid_slope_and_bounds(self):
        for slope in (0., -1., float("nan"), .001):
            with self.assertRaises(ValueError):
                self.correction(slope=slope)

    def test_foil_can_veto_amplitude_correction(self):
        with self.assertRaisesRegex(ValueError, "threshold"):
            self.correction(foil=.301)
