import unittest

from ..dendr_peak_bounds import peak_bounds


class PassivePeakTests(unittest.TestCase):
    def test_strict_peak_boundaries(self):
        r = peak_bounds((0., .1, .2, .1, .05, .01, 0.), 1)
        self.assertEqual(r.max_peaks, 1)
        self.assertEqual(r.bands, ((2, 3),))
        self.assertTrue(r.excludes(1, 1))
        self.assertFalse(r.excludes(1, 2))
        self.assertFalse(r.excludes(3, 5))
        self.assertTrue(r.excludes(4, 5))

    def test_two_pulses_cover_an_intermediate_section(self):
        x = [0., .5] + [0.] * 30 + [.4] + [0.] * 30
        r = peak_bounds(x, 4)
        self.assertEqual(r.max_peaks, 2)
        self.assertIsNotNone(r.bands)
        self.assertTrue(r.excludes(20, 31))
        # Two sections have impulse response (n + 1) * .04 * .8**n.
        # Move off the flat maximum with a small delayed component.
        x[2] = .02
        r = peak_bounds(x, 4)
        y = [sum(x[k] * (t - k + 1) * .04 * .8**(t - k)
                 for k in range(t + 1)) for t in range(len(x))]
        peaks = [i for i in range(1, len(y) - 1) if y[i - 1] < y[i] > y[i + 1]]
        self.assertEqual(len(peaks), 2)
        self.assertIsNotNone(r.bands)
        for k in peaks:
            self.assertFalse(r.excludes(k, k))

    def test_lost_turn_is_inconclusive(self):
        r = peak_bounds([0., .4, .39, .5, 0., 0.], 1)
        self.assertEqual(r.max_peaks, 2)
        self.assertIsNone(r.bands)
        self.assertFalse(r.excludes(1, 4))

    def test_plateau_is_conservative(self):
        r = peak_bounds([0., .3, .3, 0., 0.], 0)
        self.assertEqual(r.bands, ((2, 2),))
        self.assertFalse(r.excludes(2, 2))

    def test_no_peak(self):
        for x in ([0., 0., 0.], [0., .1, .2], [.1, .1, .1]):
            r = peak_bounds(iter(x), 2)
            self.assertEqual(r.max_peaks, 0)
            self.assertTrue(r.excludes(1, 1))

    def test_invalid_signal(self):
        for x in ([], [0., 1.], [0., True, 0.], [0., -1., 0.], [0., 1.1, 0.],
                  [0., float('nan'), 0.], [0., float('inf'), 0.]):
            with self.assertRaises(ValueError):
                peak_bounds(x, 1)

    def test_invalid_domain(self):
        for count in (False, 1.5, -1, 512):
            with self.assertRaises(ValueError):
                peak_bounds([0., .3, 0.], count)
        r = peak_bounds([0., .3, 0., 0.], 1)
        for a, b in ((0, 1), (2, 1), (1, 3), (True, 1), (1, 1.5)):
            with self.assertRaises(ValueError):
                r.excludes(a, b)
