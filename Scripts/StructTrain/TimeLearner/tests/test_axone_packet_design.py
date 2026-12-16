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
