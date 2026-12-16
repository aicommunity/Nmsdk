import unittest
from fractions import Fraction as Q
from math import inf, nan, nextafter

from ..common_affine_region import Affine, Region


class RegionTest(unittest.TestCase):
    def setUp(self):
        self.x, self.y = Affine(0, 1, 0), Affine(0, 0, 1)
        self.square = Region.box(-1, 1, -1, 1)

    def test_strict_opposite_half(self):
        cut = Affine(1, -1, -1)
        other = self.square.restrict(-cut)
        self.assertEqual(other.interior(), (Q(2, 3), Q(2, 3)))
        self.assertLess(cut.at(other.interior()), 0)
        self.assertEqual(other.span(self.x), (0, 1))

    def test_one_point_is_not_an_interior(self):
        single = self.square.restrict(Affine(-2, 1, 1))
        self.assertEqual(single.vertices, ((1, 1),))
        self.assertIsNone(single.interior())
        self.assertEqual(single.span(self.x), (1, 1))

    def test_flat_and_empty(self):
        flat = self.square.restrict(self.x).restrict(-self.x)
        self.assertEqual(flat.span(self.x), (0, 0))
        self.assertEqual(flat.restrict(self.y).span(self.y), (0, 1))
        self.assertIsNone(flat.interior())
        empty = flat.restrict(self.x, Q(1, 100000))
        self.assertFalse(empty.restrict(self.y).vertices)
        with self.assertRaises(ValueError):
            empty.span(self.x)

    def test_next_float_is_distinct(self):
        edge = nextafter(1., 0.)
        cap = self.square.restrict(self.x, edge)
        self.assertEqual(cap.span(self.x), (Q(edge), 1))
        self.assertGreater(self.x.at(cap.interior()), edge)
        # Rounding an interior point can return a boundary.
        self.assertEqual(float(self.x.at(cap.interior())), 1.)

    def test_order_and_scaling(self):
        p = self.square.restrict(Affine(1, -3, 0)).restrict(self.y, Q(1, 5))
        q = self.square.restrict(self.y, Q(1, 5)).restrict(Affine(2, -6, 0))
        self.assertEqual(set(p.vertices), set(q.vertices))
        self.assertEqual(p.span(Affine(0, 3, -1))[1], Q(4, 5))

    def test_fixed_parameter(self):
        line = Region.box(-2, 2, 0, 0).restrict(self.x, -1)
        self.assertEqual(line.span(Affine(1, 1, 1)), (0, 3))
        self.assertIsNone(line.interior())

    def test_invalid_inputs(self):
        for bad in (True, inf, -inf, nan, "0"):
            with self.assertRaises(ValueError):
                Affine(0, bad, 1)
            with self.assertRaises(ValueError):
                self.square.restrict(self.y, bad)
        with self.assertRaises(ValueError):
            Region.box(1, -1, 0, 0)
