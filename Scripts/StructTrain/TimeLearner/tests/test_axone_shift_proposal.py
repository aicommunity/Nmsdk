import unittest
from unittest.mock import patch

from .. import axone_shift_proposal as qualified
from .. import axone_stem_transfer as stem
from ..axone_development_response import _soma
from ..axone_mean_timing import Sample


class ShiftProposalTest(unittest.TestCase):
    def setUp(self):
        self.center = (20, 89, 247, 520)
        self.old = dict(initial=(40,) * 4, frequency=20000, threshold=1.,
                        gain=2.153075797818965, stem_threshold=.019685861489238645,
                        archive_sha256=stem.ARCHIVE_SHA256)
        self.new = dict(self.old, gain=2.1598832842500046, stem_threshold=.019279869369902336)
        self.trace = self.observe((107, 187, 335, 607))

    @staticmethod
    def observe(starts):
        row = tuple(t for a in starts for t in (a, a + 20))
        return [Sample(k, x, 0) for k, x in enumerate(_soma(row))]

    def test_same_silent_target_different_decisions(self):
        first = qualified.propose_for_shift(self.trace, self.center, (0, -1), **self.old)
        last = qualified.propose_for_shift(iter(self.trace), self.center, (0, -1), **self.new)
        self.assertEqual(first.transfer.status, "coincident")
        self.assertIsNone(first.proposal)
        self.assertIsNone(first.margin)
        self.assertIsNone(first.shifted_peak)
        self.assertEqual(last.transfer.status, "transferred")
        self.assertEqual(last.proposal.arrivals.delays, (540, 460, 312, 40))
        self.assertEqual(last.proposal.crossing, 632)
        self.assertAlmostEqual(last.proposal.threshold, .05798895570445592, places=14)
        self.assertAlmostEqual(last.shifted_peak, .05797373980834383, places=14)
        self.assertGreater(last.margin, 4.e-10)

    def test_coupled_transfer_uses_both_rises(self):
        result = qualified.propose_for_shift(self.trace, self.center, (1, 0), **self.old)
        self.assertEqual(result.transfer.onset_changes, (0, 1, 1, 0))
        self.assertAlmostEqual(result.shifted_peak, .05797019254162861, places=14)
        self.assertNotEqual(result.shifted_peak, result.proposal.neighbours[1])

    def test_joint_advance_checks_the_combined_peak(self):
        result = qualified.propose_for_shift(self.trace, self.center, (-1, -1), **self.old)
        self.assertEqual(result.transfer.onset_changes, (0, -1, -1, 0))
        self.assertAlmostEqual(result.shifted_peak, .0579848498321759, places=14)
        self.assertAlmostEqual(result.margin, result.proposal.threshold - result.shifted_peak)

    def test_no_proposal_for_missing_or_merged_events(self):
        normal = (27, 51, 107, 135, 255, 275, 527, 551)
        for edges in (normal[2:], normal + (590, 610), (27, 40, 47, 60) + normal[4:]):
            with patch.object(stem, "_active", side_effect=(normal, edges)):
                result = qualified.propose_for_shift((), self.center, (0, 1), **self.new)
                self.assertIsNone(result.proposal)
                self.assertIsNone(result.margin)

    def test_insufficient_clearance_with_valid_transfer(self):
        for delta in (1.e-10, 0., -1.e-7):
            with patch.object(qualified, "_response", return_value=(.05798895570445592 - delta,)):
                result = qualified.propose_for_shift(self.trace, self.center, (0, 1), **self.new)
                self.assertIsNone(result.proposal)
                self.assertAlmostEqual(result.margin, delta, places=13)

    def test_wrong_arrival_is_not_the_specified_receiver(self):
        other = self.observe((107, 189, 341, 607))
        with self.assertRaisesRegex(ValueError, "disagree"):
            qualified.propose_for_shift(other, self.center, (0, -1), **self.new)

    def test_incomplete_or_firing_window_is_rejected(self):
        for bad in (self.trace[:-1], self.trace[:-1] + [Sample(30000, 0., 1)]):
            with self.assertRaises(ValueError):
                qualified.propose_for_shift(bad, self.center, (0, -1), **self.new)

    def test_check_both_profiles(self):
        for profile in (dict(self.new, frequency=10000), dict(self.new, initial=(41,) * 4),
                        dict(self.new, threshold=.1), dict(self.new, archive_sha256="")):
            with self.assertRaises(ValueError):
                qualified.propose_for_shift(self.trace, self.center, (0, 1), **profile)
