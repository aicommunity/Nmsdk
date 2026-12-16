from unittest import TestCase
from unittest.mock import patch

from .. import axone_packet_design as packet, axone_third_delay as delay
from ..axone_development_response import ARCHIVE_SHA256, _soma
from ..axone_mean_timing import Sample


class ThirdDelayTest(TestCase):
    settings = dict(gain=2.1598832842500046, stem_threshold=.019279869369902336,
                    archive_sha256=ARCHIVE_SHA256)
    forward = (20, 94, 258, 520)
    reverse = (20, 282, 446, 520)

    def design(self, center, module=delay):
        trial = packet.prepare(center, **self.settings)
        trace = _soma(tuple(t + 80 for t in trial.transfers[0].original_edges))
        samples = (Sample(k, v, 0) for k, v in enumerate(trace))
        return module.design(samples, center, request=trial.request(), **self.settings)

    def test_existing_solution_unchanged(self):
        self.assertEqual(self.design(self.forward), self.design(self.forward, packet))

    def test_reverse_intervals_one_step(self):
        with self.assertRaisesRegex(ValueError, "no resolved threshold"):
            self.design(self.reverse, packet)
        with patch.object(delay, "_predict", wraps=delay._predict) as predict:
            result = self.design(self.reverse)
        self.assertEqual(predict.call_count, 2)
        r = result.receiver
        self.assertEqual(r.arrivals.onsets, (107, 369, 533, 616))
        self.assertEqual(r.arrivals.delays, (549, 287, 124, 40))
        self.assertEqual(r.crossing, 641)
        self.assertAlmostEqual(r.peak - max(r.neighbours), 4.426274995972257e-7, places=14)
        self.assertAlmostEqual(r.peak - max(result.shifted_peaks), 2.619435210470672e-5, places=14)
        self.assertGreater(result.margin, 4e-10)
        self.assertEqual(result.reference_request()["threshold"], 1.)
        self.assertEqual(result.reference_request()["delays"], [549, 287, 124, 40])

    def test_sign_ties_and_uncertain_boundary(self):
        self.assertEqual(delay._step(.003, -.001), 1)
        self.assertEqual(delay._step(-.001, .003), -1)
        for x, y in ((.002, -.001), (.002000001, -.001), (.003, 0.), (.003, -7e-10),
                     (.001, -.002), (-.001, -.002), (.002, .001)):
            for pair in ((x, y), (y, x)):
                with self.subTest(pair=pair), self.assertRaises(ValueError):
                    delay._step(*pair)

    def test_second_or_early_violation_stops_before_step(self):
        for early, second in ((.1, 0.), (0., .1)):
            with patch.object(delay, "_predict", return_value=(
                    (), .1, early, (second, 0., .08, .101))) as predict:
                with self.assertRaisesRegex(ValueError, "early peak or second"):
                    self.design(self.reverse)
                self.assertEqual(predict.call_count, 1)

    def test_failed_correction_never_retried(self):
        with patch.object(delay, "_predict", return_value=(
                (), .1, 0., (.05, .06, .08, .101))) as predict:
            with self.assertRaisesRegex(ValueError, "no resolved threshold"):
                self.design(self.reverse)
            self.assertEqual(predict.call_count, 2)

    def test_coupled_transfer_can_veto(self):
        with patch.object(delay, "_predict", return_value=(
                (0., .1), .1, 0., (.05,) * 4)), patch.object(delay, "_response", return_value=(.09,)):
            with self.assertRaisesRegex(ValueError, "after stem transfer"):
                self.design(self.forward)

    def test_request_checked_before_trace(self):
        trial = packet.prepare(self.forward, **self.settings)
        req = dict(trial.request(), delays=[40, 40, 41, 40])
        with self.assertRaisesRegex(ValueError, "recording"):
            delay.design((), self.forward, request=req, **self.settings)


class InternalDelayTest(TestCase):
    settings = dict(gain=2.1598832842500046, stem_threshold=.019279869369902336,
                    archive_sha256=ARCHIVE_SHA256)
    center = (20, 178, 247, 520)

    @staticmethod
    def samples(trial):
        trace = _soma(tuple(t + 80 for t in trial.transfers[0].original_edges))
        return (Sample(i, v, 0) for i, v in enumerate(trace))

    def test_middle_interval_and_one_second_delay_update(self):
        with self.assertRaisesRegex(ValueError, "third onset .*coincident"):
            packet.prepare(self.center, **self.settings)
        trial = packet.prepare(self.center, resolve_internal=True, **self.settings)
        self.assertTrue(trial.changed)
        self.assertAlmostEqual(trial.gain, 2.2795762341962313, places=14)
        self.assertAlmostEqual(trial.turn_on, .019187129213888147, places=14)
        self.assertEqual([x.onset_changes for x in trial.transfers],
                         [(0, -1, -1, 0), (0, 1, 0, 0), (0, 0, -1, 0), (0, 0, 1, 0)])
        with patch.object(delay, "_predict", wraps=delay._predict) as predict:
            result = delay.design(self.samples(trial), self.center, request=trial.request(),
                                  resolve_internal=True, **self.settings)
        self.assertEqual(predict.call_count, 2)
        self.assertEqual(result.receiver.arrivals.delays, (540, 382, 301, 40))
        self.assertEqual(result.receiver.crossing, 632)
        self.assertAlmostEqual(result.receiver.threshold, .05797602962748108, places=14)
        self.assertGreater(result.margin, 4e-10)
        self.assertEqual(result.trial, trial)

    def test_one_infeasible_prefix_stops_before_recording(self):
        with patch("Scripts.StructTrain.TimeLearner.axone_stem_fit.interior_trial",
                   return_value=None) as fit:
            with self.assertRaisesRegex(ValueError, "five stem prefixes"):
                packet.prepare(self.center, resolve_internal=True, **self.settings)
        fit.assert_called_once()

    def test_recorded_parameters_must_match_proposal(self):
        trial = packet.prepare(self.center, resolve_internal=True, **self.settings)
        for key in ("gain", "turn_on"):
            bad = dict(trial.request())
            bad[key] = self.settings["gain" if key == "gain" else "stem_threshold"]
            with self.assertRaisesRegex(ValueError, "recording"):
                delay.design((), self.center, request=bad, resolve_internal=True, **self.settings)

    def test_invalid_mode_early_excitation_and_two_obstacles(self):
        with self.assertRaisesRegex(ValueError, "boolean"):
            packet.prepare(self.center, resolve_internal=1, **self.settings)
        center = (20, 282, 446, 520)
        trial = packet.prepare(center, **self.settings)
        for early, message in ((.1, "early peak"), (0., "two unresolved")):
            with patch.object(delay, "_predict", return_value=(
                    (), .1, early, (.08, .101, .08, .101))) as predict:
                with self.assertRaisesRegex(ValueError, message):
                    delay.design(self.samples(trial), center, request=trial.request(),
                                 resolve_internal=True, **self.settings)
                predict.assert_called_once()

    def test_previous_solutions_unchanged(self):
        for center in ((20, 94, 258, 520), (20, 282, 446, 520)):
            trial = packet.prepare(center, **self.settings)
            self.assertEqual(trial, packet.prepare(center, resolve_internal=True, **self.settings))
            expected = delay.design(self.samples(trial), center, request=trial.request(),
                                    **self.settings)
            self.assertEqual(expected, delay.design(self.samples(trial), center,
                                                    request=trial.request(), resolve_internal=True,
                                                    **self.settings))
