import unittest

from ..axone_development_response import _soma
from ..axone_mean_timing import Sample
from ..axone_mean_arrivals import ReceiverState, infer_arrivals, infer_history


class ArrivalTest(unittest.TestCase):
    def setUp(self):
        edges = (107, 131, 189, 218, 341, 363, 607, 631)
        self.trace = [Sample(i, v, 0) for i, v in enumerate(_soma(edges))]
        self.profile = dict(initial=(40,) * 4, frequency=20000, threshold=1.)

    def test_arrivals_from_potential_only(self):
        plan = infer_arrivals(iter(self.trace), **self.profile)
        self.assertEqual(plan.onsets, (107, 189, 341, 607))
        self.assertEqual(plan.delays, (540, 458, 306, 40))
        self.assertLess(plan.max_error, 4.e-10)

    def test_profile(self):
        for other in (dict(initial=(40, 40, 41, 40)), dict(initial=(40.,) * 4),
                      dict(frequency=2000), dict(threshold=True), dict(threshold=.1)):
            with self.assertRaises(ValueError):
                infer_arrivals(self.trace, **{**self.profile, **other})

    def test_state_precedes_each_excitation(self):
        history = infer_history(iter(self.trace), **self.profile)
        self.assertEqual(history.proposal, infer_arrivals(self.trace, **self.profile))
        self.assertEqual(history.before[0], ReceiverState(106, 0., 0., 0.))
        self.assertEqual(len(history.before), 4)
        for state, start in zip(history.before, history.proposal.onsets):
            self.assertEqual(state.tick, start - 1)
            self.assertAlmostEqual(state.soma, self.trace[start - 1].potential, places=14)
            dendrite = (state.soma - .8 * self.trace[start - 2].potential) / .2
            self.assertAlmostEqual(state.dendrite, dendrite, places=14)
            expected = sum((1. - .95**20) * .95**(start - t - 20)
                           for t in history.proposal.onsets if t < start)
            self.assertAlmostEqual(state.transmitter, expected, places=14)

    def test_history_reconstructs_through_roundoff(self):
        exact = infer_history(self.trace, **self.profile)
        old = self.trace[340]
        self.trace[340] = Sample(340, old.potential + 2.e-10, 0)
        observed = infer_history(self.trace, **self.profile)
        self.assertEqual(observed.before, exact.before)
        self.assertGreater(observed.proposal.max_error, exact.proposal.max_error)

    def test_history_requires_full_silent_window(self):
        for tail in ([], [Sample(30000, 0., 1)], [Sample(30000, 5.e-10, 0)]):
            with self.assertRaises(ValueError):
                infer_history(iter(self.trace[:-1] + tail), **self.profile)

    def test_whole_window_is_checked(self):
        for tail in ([], [Sample(30000, 0., 1)], [Sample(30000, float("nan"), 0)],
                     [Sample(30000, 1., 0)], [Sample(29999, 0., 0)], [Sample(30000, 5.e-10, 0)]):
            with self.assertRaises(ValueError):
                infer_arrivals(self.trace[:-1] + tail, **self.profile)
        with self.assertRaises(ValueError):
            infer_arrivals(self.trace + [Sample(30001, 0., 0)], **self.profile)

    def test_corruption_and_roundoff(self):
        s = self.trace[400]
        self.trace[400] = Sample(400, s.potential + 2.e-10, 0)
        self.assertLessEqual(infer_arrivals(self.trace, **self.profile).max_error, 4.e-10)
        self.trace[400] = Sample(400, s.potential + 5.e-10, 0)
        with self.assertRaisesRegex(ValueError, "tick 400"):
            infer_arrivals(self.trace, **self.profile)

    def test_width_count_and_range(self):
        def samples(events):
            transmitter = dendrite = soma = 0.
            for k in range(30001):
                bit = any(a <= k < a + b for a, b in events)
                transmitter = .95 * transmitter + .05 * bit
                g = transmitter / 8.6
                dendrite = (1. - .2 * (1. + g)**2) * dendrite + .2 * (1. + g) * g
                soma = .8 * soma + .2 * dendrite
                yield Sample(k, soma, 0)

        base = [(100, 20), (200, 20), (350, 20)]
        for extra in ([], [(405, 20), (490, 20)], [(420, 19)], [(420, 21)],
                      [(420, 40)], [(29990, 20)], [(12500, 20)]):
            with self.assertRaises(ValueError):
                infer_arrivals(samples(base + extra), **self.profile)
