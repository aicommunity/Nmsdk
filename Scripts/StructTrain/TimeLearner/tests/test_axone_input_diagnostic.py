"""A183 preserves isolated failures while checking actual input shifts."""
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

from .. import axone_input_diagnostic as diag
from .. import axone_packet_design as packet, axone_third_delay as delay
from ..axone_development_response import ARCHIVE_SHA256, _soma
from ..axone_mean_arrivals import ArrivalProposal
from ..axone_mean_timing import Sample


class InputDiagnosticTest(TestCase):
    settings = dict(gain=2.1598832842500046, stem_threshold=.019279869369902336,
                    archive_sha256=ARCHIVE_SHA256)
    center = (20, 382, 451, 520)

    def inputs(self, center):
        trial = packet.prepare(center, resolve_internal=True, **self.settings)
        y = _soma(tuple(k + 80 for k in trial.transfers[0].original_edges))
        return trial.request(), (Sample(k, x, 0) for k, x in enumerate(y))

    def solve(self, center):
        request, samples = self.inputs(center)
        return diag.diagnose(samples, center, request=request, **self.settings)

    def test_double_correction_exposes_opposite_predictions(self):
        with patch.object(delay, "_predict", wraps=delay._predict) as predict:
            result = self.solve(self.center)
            self.assertEqual(predict.call_count, 2)
        self.assertEqual(result.corrections, (1, 2))
        self.assertEqual(result.delays, (556, 195, 116, 40))
        self.assertEqual(result.initial.delays, (556, 194, 114, 40))
        self.assertEqual(result.crossing, 648)
        self.assertEqual(result.trial.transfers[2].onset_changes, (0, 0, -1, -2))
        self.assertLess(result.transmitted[2], result.level)
        self.assertGreater(result.isolated[2], result.peak)
        self.assertLess(result.isolated_margin, 0.)
        self.assertAlmostEqual(result.level, .05831206629275624, places=14)
        self.assertAlmostEqual(result.margin, 2.4613419387989333e-6, places=14)
        self.assertFalse(hasattr(result, "development_request"))

    def test_normal_design_still_rejects_double_correction(self):
        for local in (True, False):
            request, samples = self.inputs(self.center)
            with self.assertRaisesRegex(ValueError, "two unresolved"):
                delay.design(samples, self.center, request=request, resolve_internal=True,
                             require_local=local, **self.settings)

    def test_existing_none_and_single_corrections(self):
        for center, shifts, delays in (((20, 187, 353, 520), (0, 0), (540, 373, 207, 40)),
                                       ((20, 282, 446, 520), (0, 1), (549, 287, 124, 40)),
                                       ((20, 178, 247, 520), (1, 0), (540, 382, 301, 40))):
            result = self.solve(center)
            self.assertEqual(result.corrections, shifts)
            self.assertEqual(result.delays, delays)
            self.assertGreater(result.margin, 0.)

    def test_guarded_rounding(self):
        self.assertEqual(diag._rounded_step(.01, .02), 0)
        for u, v, step in ((.003, -.001, 1), (.0019, -.001, 2)):
            self.assertEqual(diag._rounded_step(u, v), step)
            self.assertEqual(diag._rounded_step(v, u), -step)
        for u, v in ((.002, -.001), (.002000001, -.001), (.001999999, -.001),
                     (.0015, -.001), (.0014, -.001), (.001, -.003), (.001, 0.),
                     (.001, -7e-10), (float('nan'), .01)):
            with self.assertRaises(ValueError):
                diag._rounded_step(u, v)

    def test_delay_and_duration_checks(self):
        a = ArrivalProposal((100, 200, 300, 400), (340, 240, 140, 40), 0.)
        for proposal in (replace(a, delays=(340, 12000, 140, 40)),
                         replace(a, delays=(340, 240, 41, 40)),
                         replace(a, onsets=(100, 200, 300, 29999))):
            with self.assertRaises(ValueError):
                diag._apply(proposal, (1, -2))

    def test_request_and_silent_trace(self):
        req, samples = self.inputs(self.center)
        with self.assertRaisesRegex(ValueError, "recording"):
            diag.diagnose((), self.center, request=dict(req, threshold=True), **self.settings)
        with self.assertRaisesRegex(ValueError, "disagree"):
            diag.diagnose(samples, (20, 187, 353, 520),
                          request=self.inputs((20, 187, 353, 520))[0], **self.settings)
        with self.assertRaisesRegex(ValueError, "silent"):
            diag.diagnose([Sample(0, 0., 1)], self.center, request=req, **self.settings)

    def test_initial_disagreement_or_early_peak_stops_the_correction(self):
        for early, msg in ((.1, "early"), (0., "disagree")):
            with patch.object(delay, "_predict", return_value=((), .1, early, (.05,) * 4)), \
                    self.assertRaisesRegex(ValueError, msg):
                self.solve(self.center)

    def test_transfer_can_prevent_assignment(self):
        with patch.object(diag, "_response", return_value=(.2,)), \
                self.assertRaisesRegex(ValueError, "no resolved threshold"):
            self.solve(self.center)
