import unittest
from fractions import Fraction as Q
from math import nan, nextafter

from ..common_linear_certificate import minimize_last


class CertificateTest(unittest.TestCase):
    def check_identity(self, answer, rows):
        for j in range(len(answer.point) + 1):
            value = sum(m * rows[i][j] for i, m in
                        zip(answer.rows, answer.multipliers))
            self.assertEqual(value, -answer.point[-1] if j == 0
                             else int(j == len(answer.point)))
        self.assertGreaterEqual(min(answer.multipliers), 0)

    def test_two_competing_differences(self):
        cuts = [(-1, -2, 1), (-2, 1, 1)]
        answer = minimize_last((-1, 0), cuts)
        self.assertEqual(answer.point, (Q(1, 3), Q(5, 3)))
        self.check_identity(answer, [(1, 1, 0), (0, 0, 1)] + cuts)

    def test_amplitude_band(self):
        cuts = [(1, 0, -1, 0), (-1, 1, 0, 0), (-4, -1, 1, 1)]
        a = minimize_last((-2, -1, -6), cuts)
        self.assertEqual(a.point, (1, 1, 4))
        self.check_identity(a, [(2, 1, 0, 0), (1, 0, 1, 0), (6, 0, 0, 1)] + cuts)

    def test_duplicates_and_ties(self):
        a = minimize_last((0, 0), [(-1, 1, 1)] * 2 + [(0, -1, 1)])
        self.assertEqual(a.point, (Q(1, 2), Q(1, 2)))

    def test_unattainable(self):
        self.assertIsNone(minimize_last((0, 0), [(-2, 1, 0), (1, -1, 0)]))
        self.assertIsNone(minimize_last((0,), [(-1, 0)]))

    def test_close_boundaries(self):
        hi = nextafter(1., 2.)
        a = minimize_last((1,), [(-hi, 1)])
        self.assertEqual(a.point, (Q(hi),))
        self.assertIsNone(minimize_last((1,), [(-hi, 1), (1, -1)]))

    def test_empty_and_budget(self):
        self.assertEqual(minimize_last((-2,), [], max_pivots=0).point, (-2,))
        with self.assertRaises(RuntimeError):
            minimize_last((-2,), [(0, 1)], max_pivots=0)

    def test_bad_rows(self):
        for lower, cuts in [((), []), ((1,), [(1,)]), ((0,), [(nan, 1)])]:
            with self.assertRaises(ValueError):
                minimize_last(lower, cuts)
