from unittest import TestCase
from unittest.mock import patch

from .. import dendr_region_design as region, dendr_single_contact as single


class SingleContactTest(TestCase):
    ticks = (20, 282, 446, 520)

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
