"""A route is selected once, before any trial of the fitted layouts."""
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

from Scripts.StructTrain.TimeLearner import dendr_layout_choice as choice
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class LayoutChoiceTest(unittest.TestCase):
    def design(self, tip=25):
        return dict(status='check', count=1, references=[dict(tick=40), dict(tick=80)],
                    anchor=156, parameters=[dict(length=tip)])

    def test_projected_time_and_half_section_guard(self):
        # The reference time already includes the first section.
        self.assertTrue(choice._separate(self.design(26)))
        self.assertFalse(choice._separate(self.design(24)))
        for delta in (-2, -1, 0, 1, 2):
            with self.assertRaisesRegex(ValueError, 'ambiguous'):
                choice._separate(dict(self.design(), anchor=156 + delta))

    def test_pair_does_not_depend_on_the_projection(self):
        self.assertFalse(choice._separate(dict(status='check', count=2)))

    def test_refused_or_unknown_bank(self):
        with self.assertRaisesRegex(ValueError, 'insufficient'):
            choice._separate(dict(status='stop', reason='insufficient'))
        for count in (True, 1., 0, 3, None):
            with self.assertRaisesRegex(ValueError, 'count'):
                choice._separate(dict(self.design(), count=count))

    def prepare(self, design):
        ctx = ExitStack()
        self.addCleanup(ctx.close)
        fit = choice.fit
        ctx.enter_context(patch.object(fit, 'initial_job', return_value={'sha256': 'x'}))
        self.audit = ctx.enter_context(patch.object(fit, 'audit_execution'))
        ctx.enter_context(patch.object(choice, 'load', return_value={}))
        ctx.enter_context(patch.object(fit.window, 'decode', return_value=SimpleNamespace(
            ticks=(20, 382, 451, 520))))
        self.cold = ctx.enter_context(patch.object(choice.region, '_prepare',
                                                   return_value=((), design, None)))
        self.shared = ctx.enter_context(patch.object(fit, '_automatic_prepared'))
        self.separate = ctx.enter_context(patch.object(choice.four, '_place'))
        self.control = ctx.enter_context(patch.object(choice.four, '_evaluate'))

    def test_no_retry_after_failed_separation(self):
        self.prepare(self.design(26))
        self.separate.side_effect = ValueError('bad geometry')
        with self.assertRaisesRegex(ValueError, 'bad geometry'):
            choice.fit_development({}, {}, 'sample', 'input')
        self.cold.assert_called_once()
        self.separate.assert_called_once()
        self.shared.assert_not_called()
        self.control.assert_not_called()

    def test_no_retry_after_shared_refusal(self):
        self.prepare(self.design(24))
        self.shared.side_effect = ValueError('no threshold')
        with self.assertRaisesRegex(ValueError, 'no threshold'):
            choice.fit_development({}, {}, 'sample', 'input')
        self.cold.assert_called_once()
        self.shared.assert_called_once()
        self.separate.assert_not_called()

    def test_audit_precedes_design(self):
        self.prepare(self.design())
        self.audit.side_effect = ValueError('preflight')
        with self.assertRaisesRegex(ValueError, 'preflight'):
            choice.fit_development({}, {}, 'sample', 'input')
        self.cold.assert_not_called()

    def test_stops_on_ambiguous_timing(self):
        self.prepare(self.design())
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            choice.fit_development({}, {}, 'sample', 'input')
        self.shared.assert_not_called()
        self.separate.assert_not_called()

    def test_final_bounds_are_required(self):
        self.prepare(self.design(26))
        for bad in [dict(amplitude_error=1.1e-5), dict(gap=8.e-10), dict(threshold=1.)]:
            fields = dict(amplitude_error=0., gap=1.e-5, threshold=.1)
            fields.update(bad)
            self.control.return_value = SimpleNamespace(**fields)
            with self.assertRaisesRegex(EvidenceError, 'region_design_bounds'):
                choice.fit_development({}, {}, 'sample', 'input')
        self.shared.assert_not_called()
