from dataclasses import replace
import unittest
from unittest.mock import patch
import zlib

from .. import axone_packet_design as packet
from ..axone_development_response import ARCHIVE_SHA256, _soma
from ..axone_mean_timing import Sample


class PacketDesignTest(unittest.TestCase):
    def setUp(self):
        self.target = (20, 94, 258, 520)
        self.settings = dict(gain=2.1598832842500046, stem_threshold=.019279869369902336,
                             archive_sha256=ARCHIVE_SHA256)
        self.trial = packet.prepare(self.target, **self.settings)

    @staticmethod
    def samples(trial):
        return (Sample(k, v, 0) for k, v in enumerate(
            _soma(tuple(t + 80 for t in trial.transfers[0].original_edges))))

    def test_one_trace_one_proposal_and_four_shifts(self):
        request = self.trial.request()
        self.assertTrue(self.trial.changed)
        self.assertEqual(request["input"]["isi_s"], [.001, .0037, .0082, .0131])
        request["threshold"] = 1
        with patch.object(packet, "propose", wraps=packet.propose) as propose:
            r = packet.design(self.samples(self.trial), self.target, request=request,
                              **self.settings)
            propose.assert_called_once()
        self.assertEqual(r.receiver.arrivals.delays, (540, 456, 301, 40))
        self.assertEqual(r.receiver.crossing, 632)
        self.assertAlmostEqual(r.receiver.threshold, .05792673595340831, places=14)
        self.assertEqual(r.shifted_peaks, r.receiver.neighbours)
        self.assertGreater(r.margin, 4.e-10)

    def test_coupled_transfer_is_not_a_terminal_unit_shift(self):
        target = (20, 89, 247, 520)
        trial = packet.prepare(target, **self.settings)
        r = packet.design(self.samples(trial), target, request=trial.request(), **self.settings)
        self.assertFalse(r.trial.changed)
        self.assertEqual(r.trial.transfers[1].onset_changes, (0, 1, 1, 0))
        self.assertNotEqual(r.shifted_peaks[1], r.receiver.neighbours[1])

    def test_collision_prevents_recording(self):
        with self.assertRaisesRegex(ValueError, "third onset -1: coincident"):
            packet.prepare((20, 89, 247, 520), gain=2.153075797818965,
                           stem_threshold=.019685861489238645, archive_sha256=ARCHIVE_SHA256)

    def test_wrong_measurement_conditions_rejected_before_reading(self):
        for key, value in (("center", [20, 95, 258, 520]), ("threshold", True),
                           ("turn_on", .018), ("gain", self.settings["gain"]),
                           ("source", "terminal"), ("delays", [40, 40, 40, 41]),
                           ("preflight", 0), ("extra", None)):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "recording"):
                request = self.trial.request()
                request[key] = value
                packet.design((), self.target, request=request, **self.settings)
        bad = self.trial.request()
        bad["input"]["isi_s"][2] += .00005
        with self.assertRaisesRegex(ValueError, "recording"):
            packet.design((), self.target, request=bad, **self.settings)

    def test_reject_other_complete_silent_window(self):
        other = packet.prepare((20, 92, 262, 520), **self.settings)
        with self.assertRaisesRegex(ValueError, "disagree"):
            packet.design(self.samples(other), self.target, request=self.trial.request(),
                          **self.settings)

    def test_bad_margin_does_not_adjust_threshold(self):
        with patch.object(packet, "_response", return_value=(.05792673595340831,)) as trace:
            with self.assertRaisesRegex(ValueError, "insufficient separation"):
                packet.design(self.samples(self.trial), self.target, request=self.trial.request(),
                              **self.settings)
            trace.assert_called_once()

    def test_exact_native_ticks_and_silence(self):
        header = b"tick,time,source,mean,output\n"
        for record in (b"0,0,1,0,0", b"0,0,0,0,1", b"0,nan,0,0,0", b"1,0,0,0,0"):
            with self.assertRaises(ValueError):
                list(packet._samples(header + record, self.target))
        with self.assertRaises(ValueError):
            list(packet._samples(b"tick,time,source,mean,output,mean\n", self.target))

    def test_frame_integrity(self):
        payload = b"three"
        frame = len(payload).to_bytes(4, "big") + zlib.compress(payload)
        buf = b"AXQCF001" + len(frame).to_bytes(4, "big") + frame
        meta = dict(encoding="qt-qcompress-frames-v1", frame_raw_limit=65536, frame_count=1)
        self.assertEqual(list(packet._unpack(buf, meta)), [payload])
        for bad in (buf[:-1], buf + b"\x00", buf[:12] + bytes(4) + buf[16:]):
            with self.assertRaises(ValueError):
                list(packet._unpack(bad, meta))

    def test_reference_uses_fitted_delays_without_applying_local_threshold(self):
        plan = packet.design(self.samples(self.trial), self.target,
                             request=self.trial.request(), **self.settings)
        ref = plan.reference_request()
        candidate = plan.development_request()
        self.assertEqual(ref, dict(self.trial.request(), delays=[540, 456, 301, 40],
                                   preflight=True))
        self.assertEqual(candidate, dict(ref, threshold=plan.receiver.threshold))
        plan.check_reference(ref, dict(ref, threshold=1))
        ref["delays"][1] += 1
        ref["input"]["expected_source_ticks"][2] -= 1
        self.assertEqual(candidate["delays"], [540, 456, 301, 40])
        self.assertEqual(plan.reference_request()["input"]["expected_source_ticks"],
                         list(self.target))

    def test_reference_rejects_mismatched_target_threshold_and_delay(self):
        plan = packet.design(self.samples(self.trial), self.target,
                             request=self.trial.request(), **self.settings)
        ref = plan.reference_request()
        for bad in (self.trial.request(), plan.development_request(),
                    dict(ref, delays=[540, 456, 300, 40]), dict(ref, threshold=True),
                    dict(ref, center=[20, 95, 258, 520]), dict(ref, preflight=False)):
            with self.assertRaises(ValueError):
                plan.check_reference(bad, bad)
            with self.assertRaises(ValueError):
                plan.check_reference(ref, bad)

    def joint_plan(self):
        target = (20, 187, 353, 520)
        trial = packet.prepare(target, **self.settings)
        return packet.design(self.samples(trial), target, request=trial.request(), **self.settings)

    def test_single_joint_displacement_for_two_fixed_levels(self):
        plan = self.joint_plan()
        before = plan.development_request()
        with patch.object(packet, "check_transfer", wraps=packet.check_transfer) as check:
            high = packet.check_joint_shift(plan, threshold=plan.receiver.threshold,
                                            archive_sha256=ARCHIVE_SHA256)
            check.assert_called_once()
        self.assertTrue(high.separates)
        self.assertEqual(high.transfer.shifted, (20, 188, 354, 520))
        self.assertEqual(high.arrivals, (607, 608, 608, 607))
        self.assertIsNone(high.first_crossing)
        self.assertEqual(high.margin, plan.margin)
        low = packet.check_joint_shift(plan, threshold=.05046051121185796,
                                       archive_sha256=ARCHIVE_SHA256)
        self.assertFalse(low.separates)
        self.assertEqual(low.first_crossing, 627)
        self.assertEqual(low.peak, high.peak)
        self.assertEqual(plan.development_request(), before)

    def test_joint_displacement_uses_observed_timing(self):
        plan = self.joint_plan()
        actual = plan.trial.transfers[1]
        with patch.object(packet, "check_transfer", return_value=actual):
            result = packet.check_joint_shift(plan, threshold=plan.receiver.threshold,
                                              archive_sha256=ARCHIVE_SHA256)
        self.assertEqual(result.peak, plan.shifted_peaks[1])
        self.assertEqual(result.arrivals, (607, 608, 607, 607))

    def test_joint_rejects_bad_level_and_ambiguous_decision(self):
        plan = self.joint_plan()
        for level in (True, float("nan"), 0., 1.1, plan.receiver.peak,
                      max(plan.shifted_peaks) + 1.e-10, .0514571010315823):
            with self.subTest(level=level), self.assertRaises(ValueError):
                packet.check_joint_shift(plan, threshold=level, archive_sha256=ARCHIVE_SHA256)
        self.assertFalse(packet.check_joint_shift(plan, threshold=1.,
                                                  archive_sha256=ARCHIVE_SHA256).separates)

    def test_joint_refuses_collision_or_unmatched_stem(self):
        plan = self.joint_plan()
        actual = plan.trial.transfers[1]
        for failure in (replace(actual, onset_changes=None, status="missing"),
                        replace(actual, onset_changes=(0,) * 4, status="coincident"),
                        replace(actual, original_edges=(26,) + actual.original_edges[1:])):
            with patch.object(packet, "check_transfer", return_value=failure), self.assertRaises(ValueError):
                packet.check_joint_shift(plan, threshold=plan.receiver.threshold,
                                         archive_sha256=ARCHIVE_SHA256)

    def test_joint_selection_earlier_and_tie(self):
        plan = self.joint_plan()
        with patch.object(packet, "check_transfer", wraps=packet.check_transfer) as check:
            for peaks, expected in (((.05, .04, .05, .04), -1), ((.05,) * 4, 1)):
                packet.check_joint_shift(replace(plan, shifted_peaks=peaks),
                                         threshold=plan.receiver.threshold,
                                         archive_sha256=ARCHIVE_SHA256)
                self.assertEqual(check.call_args.args[1], (expected, expected))

    def test_compensation_uses_one_packet_and_fixed_level(self):
        target = (20, 89, 247, 520)
        trial = packet.prepare(target, **self.settings)
        plan = packet.design(self.samples(trial), target, request=trial.request(), **self.settings)
        before = plan.development_request()
        with patch.object(packet, "_response", wraps=packet._response) as response:
            result = packet.check_compensation(plan, threshold=plan.receiver.threshold,
                                               archive_sha256=ARCHIVE_SHA256)
            response.assert_called_once()
        self.assertEqual(result.transfer.shifted, (20, 90, 246, 520))
        self.assertEqual(result.transfer.onset_changes, (0, 1, 0, 0))
        self.assertEqual(result.arrivals, (607, 608, 607, 607))
        self.assertAlmostEqual(result.peak, .05798336106516228, places=14)
        self.assertTrue(result.separates)
        self.assertIsNone(result.first_crossing)
        self.assertAlmostEqual(result.margin, result.threshold - result.peak, places=14)
        self.assertEqual(plan.development_request(), before)

    def test_no_additional_receiver_calculation_without_coupling(self):
        plan = self.joint_plan()
        with patch.object(packet, "_response") as response:
            self.assertIsNone(packet.check_compensation(plan, threshold=plan.receiver.threshold,
                                                       archive_sha256=ARCHIVE_SHA256))
            response.assert_not_called()
        for level, profile in ((True, ARCHIVE_SHA256), (.05, "0" * 64)):
            with self.assertRaises(ValueError):
                packet.check_compensation(plan, threshold=level, archive_sha256=profile)

    def test_compensation_checks_the_measured_shift(self):
        plan = self.joint_plan()
        displaced = plan.trial.transfers[0]
        with patch.object(packet, "compensate_third", return_value=displaced):
            result = packet.check_compensation(plan, threshold=.05046051121185796,
                                               archive_sha256=ARCHIVE_SHA256)
        self.assertEqual(result.peak, plan.shifted_peaks[0])
        self.assertFalse(result.separates)
        self.assertIsNotNone(result.first_crossing)
        bad = replace(displaced, onset_changes=None, status="missing")
        with patch.object(packet, "compensate_third", return_value=bad), self.assertRaises(ValueError):
            packet.check_compensation(plan, threshold=.05, archive_sha256=ARCHIVE_SHA256)
