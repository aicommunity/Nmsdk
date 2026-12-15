import math
import unittest

from ..axone_development_response import _soma
from ..axone_mean_threshold import SHIFTS, _midpoint, _response, propose
from ..axone_mean_timing import Sample


class ReceiverTest(unittest.TestCase):
    def setUp(self):
        self.profile = dict(initial=(40,) * 4, frequency=20000, threshold=1.)
        self.original = (107, 189, 341, 607)
        self.trace = self.observe(self.original)

    @staticmethod
    def observe(starts):
        row = tuple(t for a in starts for t in (a, a + 20))
        return [Sample(k, x, 0) for k, x in enumerate(_soma(row))]

    def test_from_silent_record(self):
        plan = propose(iter(self.trace), **self.profile)
        self.assertEqual(plan.arrivals.onsets, self.original)
        self.assertEqual(plan.arrivals.delays, (540, 458, 306, 40))
        self.assertEqual((plan.crossing, plan.peak_tick), (632, 632))
        self.assertLess(max(plan.neighbours), plan.threshold)
        self.assertLess(plan.early, plan.threshold)
        self.assertLess(plan.threshold, plan.peak)
        self.assertAlmostEqual(plan.threshold, .05795598214511886, places=14)

    def test_delay_translation(self):
        starts = self.original
        delays = (540, 458, 306, 40)
        for i, step in SHIFTS:
            shifted = list(starts)
            shifted[i] += step
            edges = tuple(t for a in shifted for t in (a, a + 20))
            expected = [_soma(tuple(t + d - 40 for t in edges)) for d in delays]
            self.assertEqual(_response(shifted, delays),
                             tuple(math.fsum(row) / 4. for row in zip(*expected)))

    def test_unresolved_threshold(self):
        for early, foils in [(.5, [.1] * 4), (.2, [.5] * 4),
                             (.2, [.5 - 7.e-10] * 4), (.1, [.1] * 3),
                             (float("nan"), [.1] * 4), (.1, [float("inf")] * 4)]:
            with self.assertRaises(ValueError):
                _midpoint(.5, early, foils)
        self.assertAlmostEqual(_midpoint(.5, .4, [.3] * 4), .45)

    def test_unresolved_neighbour_and_truncation(self):
        with self.assertRaisesRegex(ValueError, "unresolved"):
            propose(self.observe((107, 128, 341, 607)), **self.profile)
        with self.assertRaisesRegex(ValueError, "truncated"):
            _response((18000, 18500, 19300, 29800), (11840, 11340, 10540, 40))

    def test_no_proposal_for_firing_or_unequal_paths(self):
        with self.assertRaises(ValueError):
            propose(self.trace, **dict(self.profile, initial=(40, 41, 40, 40)))
        self.trace[-1] = Sample(30000, 0., 1)
        with self.assertRaises(ValueError):
            propose(self.trace, **self.profile)
