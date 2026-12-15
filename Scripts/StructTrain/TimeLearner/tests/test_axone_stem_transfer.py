import unittest
from unittest.mock import patch

from .. import axone_stem_transfer as stem


class StemTransferTest(unittest.TestCase):
    def setUp(self):
        self.center = (20, 89, 247, 520)
        self.profile = dict(archive_sha256=stem.ARCHIVE_SHA256,
                            gain=2.153075797818965, threshold=.019685861489238645)
        self.updated = dict(self.profile, gain=2.1598832842500046,
                            threshold=.019279869369902336)

    def test_equal_onsets_with_distinct_widths(self):
        result = stem.check_transfer(self.center, (0, -1), **self.profile)
        self.assertEqual(result.status, "coincident")
        self.assertFalse(result.preserves_shift)
        self.assertEqual(result.onset_changes, (0, 0, 0, 0))
        self.assertEqual(result.original_edges[4:6], (255, 275))
        self.assertEqual(result.shifted_edges[4:6], (255, 281))

    def test_coupled_change_is_not_independent_transfer(self):
        result = stem.check_transfer(self.center, (1, 0), **self.profile)
        self.assertEqual(result.status, "coupled")
        self.assertFalse(result.preserves_shift)
        self.assertEqual(result.onset_changes, (0, 1, 1, 0))
        self.assertEqual(result.shifted, (20, 90, 247, 520))

    def test_new_stem_preserves_third_pulse(self):
        for step in (-1, 1):
            with self.subTest(step=step):
                result = stem.check_transfer(self.center, (0, step), **self.updated)
                self.assertTrue(result.preserves_shift)
                self.assertEqual(result.onset_changes, (0, 0, step, 0))
                self.assertEqual(result.original_edges[::2], (27, 107, 255, 527))

    def test_joint_advance(self):
        result = stem.check_transfer((20, 85, 235, 520), (-1, -1), **self.profile)
        self.assertEqual(result.status, "transferred")
        self.assertEqual(result.onset_changes, (0, -1, -1, 0))

    def test_counts_and_merged_excitation_are_not_aligned_by_index(self):
        normal = (27, 51, 107, 135, 255, 275, 527, 551)
        for status, other in [("missing", normal[2:]), ("extra", normal + (590, 610)),
                              ("unresolved", (27, 40, 47, 60) + normal[4:])]:
            for pair in ((normal, other), (other, normal)):
                with self.subTest(status=status), patch.object(stem, "_active", side_effect=pair):
                    result = stem.check_transfer(self.center, (0, 1), **self.profile)
                    self.assertEqual(result.status, status)
                    self.assertIsNone(result.onset_changes)
                    self.assertFalse(result.preserves_shift)

    def test_wrong_magnitude(self):
        first = (27, 51, 107, 135, 255, 275, 527, 551)
        second = first[:4] + (257, 277) + first[6:]
        with patch.object(stem, "_active", side_effect=(first, second)):
            result = stem.check_transfer(self.center, (0, 1), **self.profile)
        self.assertEqual(result.status, "distorted")
        self.assertEqual(result.onset_changes, (0, 0, 2, 0))

    def test_reject_invalid_source_and_shift_before_running(self):
        with patch.object(stem, "_active") as run:
            for center, shift in [((20, 60, 200, 520), (-1, 0)),
                                  ((20, 89, 480, 520), (0, 1)),
                                  ((20, 89, 129, 520), (1, 0)),
                                  ((20, 89, 247, 521), (0, 1)),
                                  ((19, 89, 247, 520), (1, 0)),
                                  ((20, 89., 247, 520), (0, 1)), ((), (1, 0))]:
                with self.subTest(center=center), self.assertRaisesRegex(ValueError, "ticks"):
                    stem.check_transfer(center, shift, **self.profile)
            for shift in (None, (), (0,), (0, 0), (1, -1), (2, 0), (0, 1.), (True, 0)):
                with self.subTest(shift=shift), self.assertRaisesRegex(ValueError, "shift"):
                    stem.check_transfer(self.center, shift, **self.profile)
            run.assert_not_called()

    def test_reject_unsupported_profile(self):
        for key, value in (("archive_sha256", "0" * 64), ("gain", 2.401),
                           ("gain", float("nan")), ("threshold", float("inf")),
                           ("threshold", .015), ("gain", True), ("threshold", None)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                stem.check_transfer(self.center, (1, 0), **dict(self.profile, **{key: value}))
