"""Checks for the target-only projection and its separate diagnostics."""
import unittest
from unittest.mock import patch

from Scripts.StructTrain.TimeLearner import dendr_four_sites as four
from Scripts.StructTrain.TimeLearner import dendr_shift_bounds as bounds


class FourSitesTest(unittest.TestCase):
    ticks = (20, 382, 451, 520)
    start = four.region.Layout(35, 18, 53684940)
    ref = .05997837906650828

    def test_derivatives_match_independent_forward_expansion(self):
        layout = four.region.Layout(13, 6, 48000000)
        tick, tip = 545, 15
        center = four.region._signal(self.ticks)[:tick + 1]
        signal = four.region.inp.transmitter(center, 20., 20.)
        grad, amp = four._derivatives(layout, tip, signal, tick, 543, 0., (-.01, .02, 0.))
        model = four.region.Layout(13, 6, 48000000, -.01, .02)
        obs = bounds.estimate(model, self.ticks, tick, tip=tip)
        self.assertEqual(len(obs.shifts), 4)
        for shift in obs.shifts:
            t = self.ticks[shift.pulse]
            loss = grad[t + 19] - grad[t - 1] if shift.offset < 0 else grad[t] - grad[t + 20]
            self.assertAlmostEqual(loss, shift.linear, places=14)
        y, = four.region._trace((model, self.ticks, True, False), middle_contacts=1)
        self.assertAlmostEqual(y[543], amp, places=14)

    def test_step_and_projection(self):
        p = four._step(self.start, 125, self.ticks, 544, 543, self.ref, (0.,) * 3)
        dest = four._layout(self.start, 125, p, move=True)
        self.assertEqual((dest.length, dest.site, dest.resistance), (37, 18, 53992005))
        self.assertAlmostEqual(dest.distal, .019768569821157024, places=12)
        self.assertAlmostEqual(dest.middle, -.012757038339045807, places=12)

    def test_invalid_moves_are_not_clipped(self):
        for p in ((.021, 0., 0.), (0., -1., 0.), (0., 5., 0.), (0., 0., .021),
                  (0., 0., float('nan'))):
            with self.assertRaises(ValueError):
                four._layout(self.start, 125, p, move=True)
        with self.assertRaises(ValueError):
            four._layout(self.start, 125, (0., .041, 0.), move=False)

    def test_fixed_step_changes_no_site(self):
        dest = four._layout(self.start, 125, (.01, .04, -.01), move=False)
        self.assertEqual((dest.length, dest.site), (35, 18))

    def test_no_retry_with_other_contact_counts(self):
        with patch.object(four.region, '_prepare', return_value=(
                None, dict(status='check', count=2), None)) as prepare:
            with self.assertRaisesRegex(ValueError, "single middle"):
                four.place({}, self.ticks)
        prepare.assert_called_once()

    def test_only_the_target_is_used_to_place_contacts(self):
        design = dict(status='check', count=1, anchor=544, third=dict(tick=543),
                      middle=18, resistance=53684940, parameters=[dict(length=125)],
                      references=[{}, dict(tick=407), dict(value=self.ref)])
        calls = []

        def observe(fn, tasks):
            calls.extend(tasks)
            return map(fn, tasks)

        with patch.object(four.region, '_prepare', return_value=(None, design, None)), \
                patch.object(four.region.cold, '_initial_parameters',
                             return_value=(None, (20., 20., 1.))):
            plan = four.place({}, self.ticks, map_tasks=observe)
        self.assertEqual([(t, solo) for _, _, t, solo in calls],
                         [(self.ticks, False), (self.ticks, True)])
        self.assertEqual(plan.selected.resistance, 53730943)
        self.assertEqual(plan.projected.length, plan.selected.length)
        self.assertAlmostEqual(plan.selected.distal, .02876067196974227, places=12)

    def test_controls_cannot_retune_threshold(self):
        plan = four.Placement(self.ticks, self.start, self.start, self.start, 125, 544, .06)
        def traces(fn, tasks):
            self.assertEqual(len(tasks), 8)
            for peak in (.1, .08, .08, .08, .08, .09, .07, .06):
                yield [0.] * 544 + [peak] + [0.] * 4

        with patch.object(four, 'place', return_value=plan) as fit:
            with self.assertRaisesRegex(ValueError, "additional control"):
                four.propose({}, self.ticks, map_tasks=traces)
        fit.assert_called_once()
