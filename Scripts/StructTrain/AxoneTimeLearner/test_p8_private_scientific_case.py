import copy
import json
import math
import os
from pathlib import Path
import unittest

import p8_common_input_panels as panels
import p8_private_scientific_case as case
import p8_training_input_bindings as training


class PrivateScientificCaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ['AXONE_P8_PRIVATE_CASE_INPUT_ROOT'])
        cls.bin_commit = os.environ['AXONE_P8_PRIVATE_CASE_INPUT_BIN']

    @classmethod
    def raw(cls, name):
        return (cls.root / name).read_bytes()

    def inputs(self, factors=None):
        f = factors or case.FIRST_COHORT[-2]
        return {key: self.raw(name) for key, name in case.input_paths(*f[:6]).items()}

    def build(self, factors=None, inputs=None, commit=None):
        f = factors or case.FIRST_COHORT[-2]
        return case.build(inputs or self.inputs(f), schedule=f[-1], input_bin_commit=commit or self.bin_commit)

    def test_first_seven_preserve_every_duration_and_the_paired_schedules(self):
        values = case.first_cohort(self.raw, input_bin_commit=self.bin_commit)
        self.assertEqual(len(values), 7)
        self.assertEqual({v['factors']['span_ms'] for v in values.values()}, set(panels.SPANS))
        self.assertEqual(len({v['planned_physical_execution_sha256'] for v in values.values()}), 7)
        pair = [v for v in values.values() if v['factors']['receiver_count'] == 2]
        self.assertEqual({v['schedule'] for v in pair}, set(case.SCHEDULES))

    def test_single_recipient_cases_do_not_retrain_the_old_P5_target_zero(self):
        for factors in case.FIRST_COHORT[:5]:
            value = self.build(factors)
            self.assertEqual(value['training_binding']['receiver_targets'][0]['target_sample_id'], 'matrix_7')

    def test_target_bits_ticks_and_full_original_annotations_survive(self):
        for factors in case.FIRST_COHORT:
            inputs = self.inputs(factors)
            value = self.build(factors, inputs)
            self.assertEqual(value['training_binding'], json.loads(inputs['training_binding']))
            self.assertEqual(value['calibration_declaration'], json.loads(inputs['calibration']))

    def test_no_independent_Test_pattern_is_embedded_in_TrainCal_source(self):
        for factors in case.FIRST_COHORT:
            inputs = self.inputs(factors)
            value = self.build(factors, inputs)
            corpus = json.loads(inputs['corpus'])
            forbidden = {tuple(training.bits(row['isi_s'])) for row in corpus['independent_test_foils']}
            actual = set()

            def visit(node):
                if type(node) is dict:
                    if 'isi_s' in node:
                        actual.add(tuple(training.bits(node['isi_s'])))
                    for child in node.values():
                        visit(child)
                elif type(node) is list:
                    for child in node:
                        visit(child)

            visit(value)
            self.assertTrue(actual)
            self.assertFalse(actual & forbidden)
            self.assertFalse(value['independent_Test_available_to_training'])
            self.assertNotIn('evaluation_declaration', value)

    def test_own_target_Cal_and_later_Test_projections_keep_their_counts(self):
        value = self.build()
        self.assertEqual(value['maximum_train_windows'], 256)
        self.assertEqual(value['fresh_joint_windows'], 2)
        self.assertEqual(value['maximum_Cal_windows'], 54)
        self.assertEqual(value['later_evaluation_windows'], 268)
        self.assertEqual(value['later_primary_Test_windows_per_receiver'], 257)
        self.assertEqual(value['later_fresh_imports'], 3)

    def test_case_metadata_cannot_grant_runtime_authority(self):
        value = self.build()
        self.assertFalse(value['runtime_execution_allowed'])
        self.assertIsNone(value['actual_runtime_authority'])
        changed = copy.deepcopy(value)
        changed['runtime_execution_allowed'] = True
        with self.assertRaisesRegex(ValueError, 'source_case_changed'):
            case.validate(changed, self.raw)

    def test_repackaging_input_JSON_does_not_create_a_new_physical_claim_key(self):
        inputs = self.inputs()
        first = self.build(inputs=inputs)
        inputs['training_binding'] = json.dumps(json.loads(inputs['training_binding']), separators=(',', ':')).encode()
        second = self.build(inputs=inputs)
        self.assertNotEqual(first['input_records']['training_binding'], second['input_records']['training_binding'])
        self.assertEqual(first['planned_physical_execution_sha256'], second['planned_physical_execution_sha256'])

    def test_new_publication_commit_alone_does_not_create_a_new_claim_key(self):
        first = self.build()
        second = self.build(commit='f'*40 if self.bin_commit != 'f'*40 else 'e'*40)
        self.assertNotEqual(first['input_bin_commit'], second['input_bin_commit'])
        self.assertEqual(first['planned_physical_execution_sha256'], second['planned_physical_execution_sha256'])

    def test_schedule_pair_has_identical_physics_targets_Cal_and_budgets(self):
        sequential = self.build(case.FIRST_COHORT[-2])
        interleaved = self.build(case.FIRST_COHORT[-1])
        for key in ('training_binding', 'calibration_declaration', 'input_records', 'maximum_train_windows',
                    'fresh_joint_windows', 'maximum_Cal_windows', 'later_evaluation_windows'):
            self.assertEqual(sequential[key], interleaved[key])
        self.assertNotEqual(sequential['planned_physical_execution_sha256'], interleaved['planned_physical_execution_sha256'])

    def test_changed_Cal_target_assignment_is_rejected(self):
        inputs = self.inputs()
        value = json.loads(inputs['calibration'])
        value['recipients'][0]['target_sample_id'] = 'matrix_7'
        inputs['calibration'] = panels.canonical(value)
        with self.assertRaises(ValueError):
            self.build(inputs=inputs)

    def test_Test_row_substitution_into_Cal_is_rejected(self):
        inputs = self.inputs()
        value = json.loads(inputs['calibration'])
        foil = json.loads(inputs['corpus'])['independent_test_foils'][0]
        value['trials'][-1]['isi_s'] = foil['isi_s']
        value['trials'][-1]['source_ticks'] = foil['expected_source_ticks']
        inputs['calibration'] = panels.canonical(value)
        with self.assertRaises(ValueError):
            self.build(inputs=inputs)

    def test_one_ULP_training_target_change_is_rejected(self):
        inputs = self.inputs()
        value = json.loads(inputs['training_binding'])
        source = value['receiver_targets'][0]['original_row']['isi_s']
        source[0] = math.nextafter(source[0], math.inf)
        inputs['training_binding'] = panels.canonical(value)
        with self.assertRaises(ValueError):
            self.build(inputs=inputs)

    def test_all_five_method_profiles_preserve_real_feedback_and_frozen_controls(self):
        for initial in training.INITIALS:
            for method in training.METHODS:
                f = (25, 2, panels.POLICIES[1], 0, initial, method, case.SCHEDULES[0])
                value = self.build(f)
                for receiver in value['training_binding']['receiver_targets']:
                    self.assertEqual(receiver['teacher_enabled'], method.startswith('teacher_'))
                    self.assertEqual(receiver['plasticity_enabled'], not method.endswith('frozen'))
                    self.assertEqual(receiver['maximum_presentations'], 128)

    def test_input_records_bind_all_six_raw_published_sources(self):
        inputs = self.inputs()
        value = self.build(inputs=inputs)
        self.assertEqual(set(value['input_records']), set(inputs))
        for key, raw in inputs.items():
            ref = value['input_records'][key]
            self.assertEqual({k: ref[k] for k in ('bytes', 'sha256')}, panels.raw_record(raw))
            self.assertTrue(ref['workspace_path'].startswith('Configs/'))

    def test_sixteen_cyclic_receivers_keep_eight_classes_and_no_new_replicates(self):
        f = (25, 16, panels.POLICIES[1], 0, 'uniform', 'managed', case.SCHEDULES[0])
        value = self.build(f)
        self.assertEqual(value['training_binding']['unique_target_classes'], 8)
        self.assertEqual(value['later_evaluation_windows'], 280)
        self.assertTrue(value['training_binding']['training_input_policy']['targets_are_not_independent_training_replicates'])

    def test_different_declared_initial_physics_has_a_different_claim_key(self):
        uniform = self.build()
        hetero = self.build((25, 2, panels.POLICIES[1], 0, 'hetero', 'managed', case.SCHEDULES[0]))
        self.assertNotEqual(uniform['planned_physical_execution_sha256'], hetero['planned_physical_execution_sha256'])


if __name__ == '__main__':
    unittest.main()
