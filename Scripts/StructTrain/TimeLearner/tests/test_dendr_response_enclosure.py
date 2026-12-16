import unittest
from fractions import Fraction as Q

from ..dendr_response_enclosure import enclose


class EnclosureTest(unittest.TestCase):
    params = dict(size=4, site=2, resistance=80000000)

    def test_exact_zero_before_input(self):
        result = enclose((2,), 23, **self.params)
        self.assertEqual(result.lower[:2], (0, 0))
        self.assertEqual(result.upper[:2], (0, 0))
        self.assertGreater(result.lower[2], 0)

    def test_first_tick_with_rational_reference(self):
        for direction in (-1, 0, 1):
            v = Q(0)
            for i in range(4, -1, -1):
                g = (Q(1, 4) * (1 + direction * Q(2, 100)) if i == 2
                     else Q(5, 43) if i in (1, 4) else 0)
                c = 1 + direction * (Q(4, 100) if i > 2 else Q(2, 100) if i == 2 else 0)
                z = g / 20
                v = (1 + z) * (v + z) / (5 * c)
            r = enclose((0,), 19, **self.params)
            self.assertLessEqual(r.lower[0], v * r.scale)
            self.assertGreaterEqual(r.upper[0], v * r.scale)

    def test_point_box_and_tail(self):
        r = enclose((0, 60), 180, radii=(0, 0, 0), **self.params)
        other = enclose((0, 60), 700, **self.params)
        self.assertTrue(all(a <= b <= c <= d for a, b, c, d in
                            zip(other.lower, r.lower, r.upper, other.upper)))
        self.assertLess(max(other.upper[181:]), other.scale)
        long = enclose((0, 60), 700, radii=(0, 0, 0), **self.params)
        self.assertLessEqual(max(long.upper[181:]), r.tail_upper)
        self.assertLessEqual(*r.maximum())

    def test_precision_inclusion(self):
        x = enclose((0,), 90, digits=12, **self.params)
        y = enclose((0,), 90, digits=20, **self.params)
        self.assertTrue(all(a * 10**8 <= b <= c <= d * 10**8 for a, b, c, d
                            in zip(x.lower, y.lower, y.upper, x.upper)))

    def test_domain_restrictions(self):
        for updates in [dict(ticks=()), dict(ticks=(0, 19)), dict(end=18),
                        dict(site=1), dict(site=4), dict(resistance=1000000),
                        dict(digits=2), dict(radii=(1, 2, 11)), dict(end=True)]:
            p = dict(ticks=(0,), end=30, **self.params)
            with self.assertRaises(ValueError):
                enclose(**(p | updates))
