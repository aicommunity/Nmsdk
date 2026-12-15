"""Independent checks for one spatial estimate, with no simulator calls."""
import unittest
from math import comb

from Scripts.StructTrain.TimeLearner import dendr_initial_placement as placement
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class Placement(unittest.TestCase):
    def test_passive_mean(self):
        # The sampled exponential filter has mass 1 and mean 4 even
        # though the single-section impulse response peaks at tick 0.
        alpha = .2
        n = 5
        kernel = [comb(k+n-1, n-1)*alpha**n*(1-alpha)**k for k in range(600)]
        self.assertAlmostEqual(sum(kernel), 1.)
        mean = sum(t*y for t,y in enumerate(kernel)) / n
        result = placement.estimate([0., .1, .2, .1]+[0.]*30, 22, 16, 5, 65, alpha)
        self.assertAlmostEqual(result['mean_ticks_per_section'], mean)
        self.assertEqual(result['added_sections'], n)
        self.assertEqual(result['new_length'], 10)

    def test_direction_does_not_depend_on_response_after_split(self):
        x = [0., .2, .4, .1, .2, .1]+[0.]*14
        r = placement.estimate(x, 16, 10, 3, 10, .2)
        x[12] = 50.
        self.assertEqual(placement.estimate(x, 16, 10, 3, 10, .2), r)
        self.assertEqual(r['added_sections'], 4)

    def test_no_clipping(self):
        x = [0., .2, .1]+[0.]*30
        with self.assertRaisesRegex(EvidenceError, 'exceeds_bounds'):
            placement.estimate(x, 25, 16, 3, 8, .2)

    def test_no_ambiguous_plan(self):
        for v in ([0., .1, .2, .2, .1], [.2, .1, 0., 0., 0.],
                  [0., .2, .1, .2, .1], [0., .1, 0., .1, .2], [0.]*5):
            with self.assertRaisesRegex(EvidenceError, 'unresolved'):
                placement.estimate(v+[0.]*15, 15, 5, 3, 10, .2)

    def test_contribution_with_proximal_conductance(self):
        # The proximal synapses continue to change the transfer coefficient.
        zero = [0.]*60
        distal = [0., 1e-8, .3e-8]+zero[3:]
        mid = zero[:6]+[1.5e-8]*12+zero[18:]
        near = zero[:12]+[2.e-8]*12+zero[24:]
        full = [distal, mid, near]
        for distance in (4, 8):
            predicted = placement.shared_drive(full, distance, 3)
            total = placement.inp.whole(full, distance, 3)
            proximal = placement.inp.whole([zero, mid, near], distance, 3)
            isolated = placement.inp.isolated(distal, distance)
            for x, y, d in zip(total, proximal, predicted):
                self.assertAlmostEqual(x-y, d, delta=1.e-15)
            self.assertLess(max(predicted), max(isolated))

    def test_trace_lengths(self):
        with self.assertRaisesRegex(EvidenceError, 'missing_trace'):
            placement.shared_drive([[0.], [0.], []], 4, 2)
