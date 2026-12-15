import unittest

from ..axone_development_response import ARCHIVE_SHA256, _active
from ..axone_segment_bounds import Prefix, constraints, interior_trial


def _packet(second, third):
    return tuple(t for a in (20, second, third, 520) for t in (a, a + 20))


_STEM = (
    Prefix(_packet(85, 235), (27, 51, 103, 126, 244)),
    Prefix(_packet(84, 235), (27, 51, 102)),
    Prefix(_packet(85, 236), (27, 51, 103, 126, 245)),
)


class SegmentBoundsTest(unittest.TestCase):
    def test_fixed_gain_conflict(self):
        domain = constraints(_STEM, archive_sha256=ARCHIVE_SHA256)
        lower, upper = domain.threshold_bounds(2.)
        self.assertEqual((lower.packet, lower.tick), (2, 244))
        self.assertEqual((upper.packet, upper.tick), (1, 102))
        self.assertAlmostEqual(lower.value(2.), .02017112869230458, places=13)
        self.assertAlmostEqual(upper.value(2.), .019874293690998142, places=13)

    def test_shift_survives_first_branch_segment_only(self):
        domain = constraints(_STEM, archive_sha256=ARCHIVE_SHA256)
        left, right = domain.gain_bounds()
        self.assertAlmostEqual(left, 1.98175933847571, places=12)
        self.assertAlmostEqual(right, 1.99471556507255, places=12)
        gain, threshold = interior_trial(_STEM, archive_sha256=ARCHIVE_SHA256)
        self.assertAlmostEqual(gain, 1.98823745177413, places=12)
        self.assertAlmostEqual(threshold, .020303994063864874, places=13)
        stem = [_active(p.source, gain=gain, threshold=threshold) for p in _STEM]
        self.assertEqual(stem, [(27, 51, 103, 126, 244, 269, 527, 550),
                                (27, 51, 102, 122, 243, 264, 527, 551),
                                (27, 51, 103, 126, 245, 271, 527, 550)])
        first = [_active(line) for line in stem]
        self.assertEqual([x[2:5:2] for x in first], [(118, 253), (117, 252), (118, 254)])
        second = [_active(line) for line in first]
        self.assertEqual({line[::2] for line in second}, {(41, 131, 262, 541)})
        self.assertEqual({_active(line)[::2] for line in second}, {(48, 144, 272, 548)})

    def test_incompatible_second_segment(self):
        packets = (
            Prefix((34, 58, 118, 144, 253, 276, 534, 558), (41, 65, 131, 152, 262)),
            Prefix((34, 58, 117, 141, 252, 275, 534, 558), (41, 65, 130)),
            Prefix((34, 58, 118, 144, 254, 277, 534, 558), (41, 65, 131, 152, 263)),
        )
        left, right = constraints(packets, archive_sha256=ARCHIVE_SHA256).gain_bounds()
        self.assertAlmostEqual(left, 1.98639610949944, places=12)
        self.assertAlmostEqual(right, 1.90627627626015, places=12)
        self.assertIsNone(interior_trial(packets, archive_sha256=ARCHIVE_SHA256))

    def test_parallel_conflict(self):
        # A forced rise before the first input cannot be obtained at positive threshold.
        impossible = (Prefix(_STEM[0].source, (10,)),)
        self.assertIsNone(interior_trial(impossible, archive_sha256=ARCHIVE_SHA256))

    def test_reject_invalid_profile_or_history(self):
        with self.assertRaises(ValueError):
            constraints(_STEM, archive_sha256="0" * 64)
        with self.assertRaises(ValueError):
            constraints((), archive_sha256=ARCHIVE_SHA256)
        for ticks in ((), (27, 51), (27, 27, 80), (27, 51, 701), (False,), (-1,)):
            with self.subTest(ticks=ticks), self.assertRaises(ValueError):
                Prefix(_STEM[0].source, ticks)
        region = constraints(_STEM, archive_sha256=ARCHIVE_SHA256)
        for gain in (0., -1., float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                region.threshold_bounds(gain)
