import math
import unittest
from unittest.mock import patch

from .. import dendr_input_prediction as inp
from .. import dendr_site_difference as sites
from ..native_evidence import EvidenceError


class SiteDifferenceTest(unittest.TestCase):
    def setUp(self):
        self.x = [[0., 1.e-8, 2.e-8, 0., 1.e-8, 0., 0.] for _ in range(3)]
        self.y = [[0., 2.e-8, 0., 1.e-8, 0., 1.e-8, 0.] for _ in range(3)]

    def test_only_local_term_changes_even_with_downstream_gating(self):
        for i in range(3):
            mixed = self.x.copy()
            mixed[i] = self.y[i]
            (a, b), terms, error = sites._split(self.x, mixed, 3, 2)
            self.assertEqual(a, inp.whole(self.x, 3, 2))
            self.assertEqual(b, inp.whole(mixed, 3, 2))
            self.assertLess(error, 1.e-14)
            self.assertGreater(max(map(abs, terms[i])), 1.e-7)
            for j in range(3):
                if j != i:
                    self.assertFalse(any(terms[j]))

    def test_swap_and_nonlinear_residual(self):
        (a, b), d, e = sites._split(self.x, self.y, 8, 4)
        (q, p), r, _ = sites._split(self.y, self.x, 8, 4)
        self.assertEqual((a, b), (p, q))
        self.assertLess(e, 1.e-14)
        for i in range(3):
            for x, y in zip(d[i], r[i]):
                self.assertAlmostEqual(x, -y, places=14)
        for j in range(len(a)):
            self.assertAlmostEqual(sum(x[j] for x in d), b[j] - a[j], places=14)

    def test_no_change(self):
        _, d, _ = sites._split(self.x, self.x, 4, 2)
        self.assertFalse(any(any(x) for x in d))

    def test_malformed_conductances_and_geometry(self):
        for value in (math.inf, math.nan, -1.e-9, 2.e-7):
            self.y[0][1] = value
            with self.assertRaises(EvidenceError):
                sites._split(self.x, self.y, 4, 2)
        for args in ((self.x, self.x, 2, 2), (self.x, self.x, 513, 2),
                     (self.x[:2], self.x, 3, 2), (self.x, [[], *self.x[1:]], 3, 2)):
            with self.assertRaises(EvidenceError):
                sites._split(*args)

    def test_high_threshold_required(self):
        with self.assertRaisesRegex(EvidenceError, 'high_only'):
            sites.contrast(dict(threshold=.5), {}, {})

    @patch.object(inp, '_contacts', return_value=(4, 2, [[86.e6], [60.e6]*2, [86.e6]], (20, 20, 1)))
    def test_unequal_clocks_moving_peak_and_unresolved_effect(self, _):
        def packet(ticks):
            high = {i+j for i in ticks for j in range(20)}
            return dict(frequency=20000, samples=[[i/20000, float(i in high)]
                                                  for i in range(30001)])
        x = packet([20, 110, 270, 520])
        with self.assertRaisesRegex(EvidenceError, 'last_pulse'):
            sites.contrast({}, x, packet([20, 110, 270, 521]))
        result, _, _ = sites.contrast({}, x, x)
        self.assertIsNone(result['dominant'])
        self.assertEqual(result['difference'], 0.)
        for y in ([0., 1., 0.], [1., 1., 0.]):
            with patch.object(sites, '_split', return_value=(
                    [[0.]*521+[1., 0., 0.], [0.]*521+y], [], 0.)):
                with self.assertRaisesRegex(EvidenceError, 'unresolved_peak'):
                    sites.contrast({}, x, x)
