"""Only same-sign training shifts enter the second-order correction."""
import unittest
from ..diagonal_estimate import estimate,TRAIN,OPPOSITE


class MixedTests(unittest.TestCase):
    def test_quadratic(self):
        def f(a,b):return 13-2*a*a-3*b*b+5*a*b+7*a-11*b
        q=estimate([f(*p) for p in TRAIN])
        self.assertEqual(q['term'],5)
        self.assertEqual(q['corrected'],[f(*p) for p in OPPOSITE])
        self.assertTrue(set(OPPOSITE).isdisjoint(TRAIN))

    def test_no_interaction(self):
        q=estimate([5-x*x-y*y for x,y in TRAIN])
        self.assertEqual(q['corrected'],q['additive'])
