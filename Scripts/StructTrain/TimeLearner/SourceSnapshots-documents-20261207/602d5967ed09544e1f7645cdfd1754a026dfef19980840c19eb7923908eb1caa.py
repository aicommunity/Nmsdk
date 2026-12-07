"""Production declaration checks; numerical/native acceptance runs on workers."""
from copy import deepcopy
import unittest

from ..capacitance_training import declare_job
from ..composite_configuration import project_training_configuration
from ..model_identity import canonical_model_sha256 as digest
from ..native_evidence import EvidenceError
from ..native_pipeline_worker import validate_job
from .test_candidate_window_training_job import cold7, job


def factor(enabled=True):
    return dict(kind='timelearner_capacitance_search_factor', schema_version=1,
        enabled=enabled, maximum_relative_change=.25 if enabled else 0.,
        search=dict(enumeration='round_robin_absolute_C0_v1', minimum_scale=.75,
            maximum_scale=1.25, subdivision_depth=0, maximum_contexts=4,
            maximum_membranes=256, maximum_cursor_elements=8192) if enabled else None)


class CapacitanceTrainingDeclarationTest(unittest.TestCase):
    def test_native_parser_gets_history_and_search_with_all_other_math_preserved(self):
        for branch in (False, True):
            for normalization in ('N0', 'N1'):
                original = job(cold7(branch=branch, n=4))
                original['configuration']['model']['normalization'] = normalization
                original['sha256'] = digest({k: v for k, v in original.items() if k != 'sha256'})
                before = deepcopy(original)
                declared = declare_job(original, 'measured-C-on', factor())
                actual = project_training_configuration(declared['configuration'])
                expected = project_training_configuration(original['configuration'])
                actual.pop('capacitance_history')
                self.assertEqual(actual.pop('capacitance_search'), factor()['search'])
                self.assertEqual(actual['search']['n0_candidate_repeats'],
                                 expected['search'].get('n0_candidate_repeats', 1))
                if 'n0_candidate_repeats' not in expected['search']:
                    actual['search'].pop('n0_candidate_repeats')
                actual['schema_version'] = expected['schema_version']
                actual['run_id'] = expected['run_id']
                self.assertEqual(actual, expected)
                self.assertEqual(original, before)
                self.assertTrue(validate_job('preflight', declared)['native_configuration_validation_required'])

    def test_implicit_repeat_default_becomes_an_explicit_native_base4_field(self):
        original = job(cold7())
        original['configuration']['search'].pop('n0_candidate_repeats', None)
        original['sha256'] = digest({k: v for k, v in original.items() if k != 'sha256'})
        declared = declare_job(original, 'native-base4-explicit-repeat', factor())
        self.assertEqual(declared['configuration']['search']['n0_candidate_repeats'], 1)
        self.assertNotIn('n0_candidate_repeats', original['configuration']['search'])

    def test_terminal_wrapper_and_control_mode_are_retained(self):
        original = job(cold7())
        config = original['configuration']
        config.update(schema_version=9, terminal_base_schema_version=7,
                      terminal_selection=dict(schema_version=1, maximum_wall_seconds=30.))
        original['calculate_mode'] = 1
        original['sha256'] = digest({k: v for k, v in original.items() if k != 'sha256'})
        declared = declare_job(original, 'external-control-C-on', factor())
        self.assertEqual(declared['configuration']['schema_version'], 9)
        self.assertEqual(declared['configuration']['terminal_selection'], config['terminal_selection'])
        self.assertEqual(declared['calculate_mode'], 1)

    def test_off_is_exactly_a_new_run_identity(self):
        original = job(cold7())
        expected = deepcopy(original)
        expected['configuration']['run_id'] = 'C-off'
        expected['sha256'] = digest({k: v for k, v in expected.items() if k != 'sha256'})
        self.assertEqual(declare_job(original, 'C-off', factor(False)), expected)

    def test_unsupported_or_ineffective_factors_fail_before_any_native_call(self):
        for defect in ('boolean', 'extra', 'range', 'zero_C', 'unused', 'no_effect', 'budget'):
            value = factor()
            if defect == 'boolean': value['enabled'] = 1
            elif defect == 'extra': value['uniform_parent_C'] = 1e-9
            elif defect == 'range': value['search']['minimum_scale'] = .5
            elif defect == 'zero_C': value['maximum_relative_change'] = 1.
            elif defect == 'unused': value['enabled'] = False
            elif defect == 'no_effect': value['search'].update(minimum_scale=1., maximum_scale=1.)
            else: value['search']['maximum_contexts'] = 5
            with self.subTest(defect=defect), self.assertRaises(EvidenceError):
                declare_job(job(cold7()), 'invalid', value)

    def test_existing_C_history_is_not_rebased_or_silently_switched_off(self):
        original = declare_job(job(cold7()), 'already-C-on', factor())
        for next_factor in (factor(), factor(False)):
            with self.assertRaisesRegex(EvidenceError, 'unchanged_C_off_source'):
                declare_job(original, 'must-not-rebase-C0', next_factor)
