import unittest
from dataclasses import replace
from unittest.mock import patch

from .. import axone_stem_fit as fit
from ..axone_development_response import ARCHIVE_SHA256
from ..axone_stem_transfer import check_transfer


class StemFitTest(unittest.TestCase):
    def setUp(self):
        self.target = (20, 94, 258, 520)
        self.nominal = dict(gain=2.1598832842500046, threshold=.019279869369902336,
                            archive_sha256=ARCHIVE_SHA256)

    def test_one_trial_for_coincident_onsets(self):
        with patch.object(fit, "interior_trial", wraps=fit.interior_trial) as trial:
            model = fit.fit_second_onset(self.target, **self.nominal)
        trial.assert_called_once()
        self.assertTrue(model.changed)
        self.assertAlmostEqual(model.gain, 2.2565676980834874, places=12)
        self.assertAlmostEqual(model.threshold, .0197382481754518, places=14)
        self.assertEqual(model.earlier.original_edges[:3], (27, 51, 111))
        self.assertEqual(model.earlier.onset_changes[1], -1)
        self.assertEqual(model.later.onset_changes[1], 1)
        self.assertEqual(model.later.original_edges, model.earlier.original_edges)
        self.assertEqual(model.later.shifted_edges[::2], (27, 112, 266, 527))

    def test_no_second_fit_after_success(self):
        profile = dict(self.nominal, gain=2.2565676980834874, threshold=.0197382481754518)
        with patch.object(fit, "interior_trial") as trial:
            model = fit.fit_second_onset(self.target, **profile)
        trial.assert_not_called()
        self.assertFalse(model.changed)
        self.assertEqual((model.gain, model.threshold), (profile["gain"], profile["threshold"]))

    def test_coupled_transfer_keeps_nominal_parameters(self):
        with patch.object(fit, "interior_trial") as trial:
            model = fit.fit_second_onset((20, 89, 247, 520), **self.nominal)
        trial.assert_not_called()
        self.assertFalse(model.changed)
        self.assertEqual(model.later.status, "coupled")

    def test_refuse_no_interior(self):
        with patch.object(fit, "interior_trial", return_value=None) as trial:
            with self.assertRaisesRegex(ValueError, "no resolved interior"):
                fit.fit_second_onset(self.target, **self.nominal)
        trial.assert_called_once()

    def test_refuse_unresolved_excitation_before_and_after_fit(self):
        valid = [check_transfer(self.target, (s, 0), **self.nominal) for s in (-1, 1)]
        missing = replace(valid[0], status="missing", onset_changes=None)
        for calls in ([valid[0], missing], valid + [missing, valid[1]]):
            with patch.object(fit, "check_transfer", side_effect=calls):
                with self.assertRaisesRegex(ValueError, "resolved excitations"):
                    fit.fit_second_onset(self.target, **self.nominal)

    def test_an_inconsistent_trial_fails(self):
        original = (self.nominal["gain"], self.nominal["threshold"])
        with patch.object(fit, "interior_trial", return_value=original):
            with self.assertRaisesRegex(ArithmeticError, "prefixes"):
                fit.fit_second_onset(self.target, **self.nominal)

    def test_require_both_neighbours_and_the_development_profile(self):
        with patch.object(fit, "interior_trial") as trial:
            for ticks, kwargs in [((20, 60, 200, 520), self.nominal),
                                  ((20, 150, 190, 520), self.nominal),
                                  (self.target, dict(self.nominal, gain=float("nan"))),
                                  (self.target, dict(self.nominal, archive_sha256=""))]:
                with self.assertRaises(ValueError):
                    fit.fit_second_onset(ticks, **kwargs)
        trial.assert_not_called()
