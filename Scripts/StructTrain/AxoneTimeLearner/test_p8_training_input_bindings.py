import copy
import json
import math
import os
from pathlib import Path
import unittest

import p8_common_input_panels as panels
import p8_training_input_bindings as binding


class TrainingInputBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ['AXONE_P8_TRAINING_INPUT_ROOT'])

    @classmethod
    def raw(cls, name):
        return (cls.root / name).read_bytes()

    def inputs(self, span=25, count=16, policy=panels.POLICIES[1], offset=0,
               initial='hetero', method='teacher_plastic'):
        name = panels.identifier(span, count, policy, offset)
        return (self.raw(panels.PANEL_BASE + name + '.json'), self.raw(panels.corpus_path(span)),
                self.raw(binding.prototype_path(span, initial, method)))

    def build(self, args, initial='hetero', method='teacher_plastic'):
        return binding.build(*args, initial=initial, method=method)

    def test_all400_panels_and_all50_original_profiles_bind_without_models(self):
        names, receivers, profiles = set(), 0, set()
        for name, value in binding.configuration_set(self.raw):
            self.assertNotIn(name, names)
            names.add(name)
            profiles.add(value['prototype']['workspace_path'])
            receivers += len(value['receiver_targets'])
            self.assertFalse(value['runtime_execution_allowed'])
            self.assertFalse(value['scientific_case_complete'])
            self.assertFalse(value['models_executed'])
        self.assertEqual(len(names), 4000)
        self.assertEqual(len(profiles), 50)
        self.assertEqual(receivers, 24800)
        type(self).all_bindings_tested = len(names)
        type(self).all_receiver_targets_tested = receivers

    def test_every_original_row_bit_tick_and_annotation_is_preserved(self):
        for span in panels.SPANS:
            args = self.inputs(span)
            corpus = json.loads(args[1])
            value = self.build(args)
            for receiver in value['receiver_targets']:
                original = corpus['historical_matrix'][receiver['target_historical_index']]
                self.assertEqual(receiver['original_row'], original)
                self.assertEqual(receiver['isi_binary64_be'], binding.bits(original['isi_s']))
                self.assertEqual(receiver['target_sample_id'], original['id'])

    def test_every_matrix_zero_teacher_retains_exact_prototype_binary64(self):
        for span in panels.SPANS:
            for initial in binding.INITIALS:
                for method in binding.METHODS:
                    args = self.inputs(span, 1, panels.POLICIES[0], 0, initial, method)
                    value = self.build(args, initial, method)
                    prototype = json.loads(args[2])
                    self.assertEqual(value['receiver_targets'][0]['teacher_first_isi_binary64_be'],
                                     binding.bits([prototype['teacher_first_isi_s']])[0])

    def test_other_teacher_targets_use_predeclared_span_offset_without_Test(self):
        for span in panels.SPANS:
            args = self.inputs(span)
            prototype = json.loads(args[2])
            for receiver in self.build(args)['receiver_targets']:
                if receiver['target_historical_index']:
                    expected = sum(receiver['original_row']['isi_s']) + prototype['teacher_offset_after_last_input_s']
                    self.assertEqual(receiver['teacher_first_isi_binary64_be'], binding.bits([expected])[0])
            self.assertFalse(self.build(args)['teacher_timing']['timing_selected_using_Test'])

    def test_Cal_and_Test_foils_are_absent_from_training_bindings(self):
        value = self.build(self.inputs())
        self.assertEqual({r['target_sample_id'] for r in value['receiver_targets']},
                         {'matrix_' + str(i) for i in range(8)})
        self.assertFalse(value['training_input_policy']['Cal_or_Test_rows_available_to_training'])
        self.assertNotIn('calibration_foils', value)
        self.assertNotIn('independent_test_foils', value)

    def test_sixteen_cyclic_receivers_keep_eight_classes_without_new_replicates(self):
        value = self.build(self.inputs())
        self.assertEqual(value['unique_target_classes'], 8)
        self.assertEqual([r['target_historical_index'] for r in value['receiver_targets']], list(range(8))*2)
        self.assertTrue(value['training_input_policy']['targets_are_not_independent_training_replicates'])

    def test_all_original_physics_rules_budgets_and_controls_are_retained(self):
        for initial in binding.INITIALS:
            for method in binding.METHODS:
                args = self.inputs(initial=initial, method=method)
                prototype = json.loads(args[2])
                value = self.build(args, initial, method)
                self.assertEqual(value['physical_and_algorithm_parameters'],
                                 {key: prototype[key] for key in binding.PROFILE_KEYS})
                for receiver in value['receiver_targets']:
                    self.assertEqual(receiver['plasticity_enabled'], prototype['plasticity_enabled'])
                    self.assertEqual(receiver['maximum_presentations'], 128)
                    self.assertEqual(receiver['teacher_enabled'], method.startswith('teacher_'))
                    self.assertEqual(receiver['local_feedback_enabled'], method != 'managed')

    def test_wrong_duration_prototype_is_rejected(self):
        args = list(self.inputs())
        args[2] = self.raw(binding.prototype_path(50, 'hetero', 'teacher_plastic'))
        with self.assertRaises(ValueError):
            self.build(args)

    def test_changed_original_prototype_ISI_is_rejected(self):
        args = list(self.inputs())
        changed = json.loads(args[2])
        changed['source_isi_s'][0] = math.nextafter(changed['source_isi_s'][0], math.inf)
        args[2] = panels.canonical(changed)
        with self.assertRaisesRegex(ValueError, 'original_prototype_target_and_corpus'):
            self.build(args)

    def test_changed_receiver_assignment_is_rejected(self):
        args = list(self.inputs())
        changed = json.loads(args[0])
        changed['receivers'][15]['target_historical_index'] = 1
        args[0] = panels.canonical(changed)
        with self.assertRaises(ValueError):
            self.build(args)

    def test_schedule_preserves_same_budget_and_names_actual_safe_step(self):
        value = self.build(self.inputs())
        schedule = value['scheduling']
        self.assertEqual(schedule['supported_coordinators'], ['complete_sessions', 'safe_step_round_robin'])
        self.assertIn('anchor_input_pair', schedule['round_robin_step'])
        self.assertIn('local_epoch', schedule['round_robin_step'])
        self.assertTrue(schedule['extra_measurements_charged_to_same_budget'])
        self.assertFalse(schedule['sessions_restarted_at_switch'])

    def test_output_one_ulp_delay_change_is_not_validated(self):
        args = self.inputs()
        changed = copy.deepcopy(self.build(args))
        rule = changed['physical_and_algorithm_parameters']['rule']
        rule['learning_rate_s'] = math.nextafter(rule['learning_rate_s'], math.inf)
        with self.assertRaisesRegex(ValueError, 'binding_changed'):
            binding.validate(changed, *args)

    def test_duplicate_JSON_keys_and_nonfinite_tokens_are_rejected(self):
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":Infinity}'):
            with self.assertRaises(ValueError):
                binding.read(raw)

    def test_runtime_flag_cannot_be_enabled_by_a_metadata_binding(self):
        args = self.inputs()
        changed = self.build(args)
        changed['runtime_execution_allowed'] = True
        with self.assertRaisesRegex(ValueError, 'binding_changed'):
            binding.validate(changed, *args)


if __name__ == '__main__':
    unittest.main()
