"""Pure declaration/routing checks; no synthetic fixture can admit a Native."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import bind_robustness_batches as binding
import retained_postcal_p7_parent as p
import robustness_primary_claim as claims
from robustness_batch_reader import declaration
from test_robustness_parent_binding import fixture as ordinary

SOURCE = Path(os.environ['AXONE_READER_SOURCE_ROOT'])


def identity_member(record):
    return dict(data_relative_path=record['path'][len(p.states.DATA)+1:].replace('\\', '/'), encoding='identity',
                raw_bytes=record['bytes'], stored_bytes=record['bytes'],
                raw_sha256=record['sha256'], stored_sha256=record['sha256'])


def fixture(state):
    """Metadata fixture only: invented manifest digests cannot pass p.admit."""
    refs = {}
    for key in ('original_native_pointer', 'existing_numeric_pointer'):
        value = state[key]
        refs[key] = dict(archive_relative=value['path'][len(p.states.DATA)+1:].replace('\\', '/'),
                         bytes=value['bytes'], sha256=value['sha256'], manifest_sha256='a'*64)
    artifacts = copy.deepcopy(state['artifacts'])
    artifacts['condition.json'] = dict(data_relative_path='fixture/condition.json', encoding='identity',
        raw_bytes=1, stored_bytes=1, raw_sha256='b'*64, stored_sha256='b'*64)
    return dict(state=state, native_reference=refs['original_native_pointer'], numeric_reference=refs['existing_numeric_pointer'],
                artifacts=artifacts, study_reference=copy.deepcopy(artifacts['condition.json']),
                partial_reference=identity_member(state['existing_numeric_result']),
                original_job_reference=identity_member(state['original_native_job_record']),
                full_original_archive_inventories_verified=True)


class RetainedPostCalP7(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = SOURCE/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/retained-postcal-parent-states-v1'
        cls.states = [json.loads((root/(name+'.json')).read_bytes()) for name in p.states.CASES]
        cls.inputs = binding.source_inputs(SOURCE)

    def value(self, ordinal=0): return p.binding(fixture(copy.deepcopy(self.states[ordinal])))

    def reject(self, change):
        value = self.value()
        change(value)
        with self.assertRaises((ValueError, KeyError)): p.shape(value)

    def test_01_all_ten_declarations_keep_false_original_test(self):
        for i in range(10):
            value = self.value(i); p.shape(value)
            self.assertIs(value['classifier_accepted_before_test'], False)
            evidence = value['retained_postcal_parent_evidence']
            self.assertIs(evidence['actual_cold_import_verified'], True)
            self.assertIs(evidence['original_p6_complete_test_attested'], False)
            self.assertIs(evidence['global_p7_matrix_admitted'], False)

    def test_02_nine_known_failed_runtimes_and_one_unknown_are_distinct(self):
        self.assertEqual([self.value(i)['retained_postcal_parent_evidence']['original_runtime_status'] for i in range(10)],
                         ['captured_failed']*9+['unknown'])
        self.reject(lambda b: b['retained_postcal_parent_evidence'].update(original_runtime_status='unknown'))

    def test_03_schema_family_and_duration_are_finite(self):
        for key, value in (('schema_version',True),('source_family','P5'),('span_ms',100),('model_id','other')):
            self.reject(lambda b,k=key,v=value: b.update({k:v}))

    def test_04_old_test_or_global_matrix_cannot_be_promoted(self):
        for key in ('original_p6_native_execution_verified','original_p6_complete_test_attested','global_p7_matrix_admitted'):
            self.reject(lambda b,k=key: b['retained_postcal_parent_evidence'].update({k:True}))

    def test_05_source_state_is_not_rewritten_after_new_cold_import(self):
        self.reject(lambda b: b['retained_postcal_parent_evidence']['state'].update(actual_cold_import_verified=True))

    def test_06_cold_proof_and_audit_policy_are_pinned(self):
        self.reject(lambda b: b['retained_postcal_parent_evidence']['cold_import_admission']['proof'].update(sha256='f'*64))
        self.reject(lambda b: b['retained_postcal_parent_evidence']['audit_policy'].update(bytes=1))

    def test_07_frozen_archive_and_original_job_cannot_be_substituted(self):
        self.reject(lambda b: b['evaluation_archive'].update(raw_sha256='f'*64))
        self.reject(lambda b: b['retained_postcal_parent_evidence']['original_native_job_record'].update(raw_sha256='f'*64))

    def test_08_partial_counts_and_threshold_are_not_completed_or_recalibrated(self):
        self.reject(lambda b: b['retained_postcal_parent_evidence']['state'].update(original_missing_windows=0))
        self.reject(lambda b: b['retained_postcal_parent_evidence']['state']['calibration'].update(threshold=.5))

    def test_09_metadata_only_context_cannot_make_a_bound_declaration(self):
        context = fixture(copy.deepcopy(self.states[0]));context['full_original_archive_inventories_verified'] = False
        with self.assertRaisesRegex(ValueError,'full_selected_parent_required'):p.binding(context)

    def test_10_every_whole_batch_retains_original_200ms_source(self):
        value = self.value(); files = binding.declaration_files([value],self.inputs,binding.ENGINEERING)
        index = json.loads(files[binding.OUTPUT+'index.json'])
        self.assertEqual(index['task_count'],54)
        self.assertIs(index['native_resource_admission_complete'],False)
        source = self.inputs[200]
        for i in range(54):
            condition = json.loads(files[binding.OUTPUT+'conditions/'+value['model_id']+f'__batch{i:03d}.json'])
            self.assertTrue(declaration(condition,value,source['plan'],source['partition'],source['corpus'],
                                       dict(classifier_accepted_before_test=False,diagnostic_evaluation=True)))

    def test_11_full_scope_keeps_all310_parents_and16740_batches(self):
        values = {name:ordinary(name) for name in binding.expected_parents()}
        for i in range(10): values[p.states.CASES[i]] = self.value(i)
        files = binding.declaration_files(list(values.values()),self.inputs)
        index = json.loads(files[binding.OUTPUT+'index.json'])
        self.assertEqual((index['model_count'],index['task_count']),(310,16740))
        self.assertIs(index['scientific_matrix_complete'],False)

    def test_12_ten_special_parents_are_not_the_full_matrix(self):
        with self.assertRaises(ValueError):binding.declaration_files([self.value(i) for i in range(10)],self.inputs)

    def test_13_cold_metadata_and_analysis_reseal_do_not_release_primary_claim(self):
        value = self.value(); files = binding.declaration_files([value],self.inputs,binding.ENGINEERING)
        condition = json.loads(files[binding.OUTPUT+'conditions/'+value['model_id']+'__batch000.json'])
        legacy = copy.deepcopy(value);legacy['schema_version'] = 1
        legacy.pop('retained_postcal_parent_evidence');legacy.pop('evidence_kind')
        self.assertEqual(claims.identity(condition,value),claims.identity(condition,legacy))
        changed = copy.deepcopy(value);changed['evaluation_analysis_pointer']['manifest_sha256'] = 'f'*64
        self.assertEqual(claims.identity(condition,value),claims.identity(condition,changed))

    def test_14_reader_uses_new_route_before_ordinary_accepted_native(self):
        spec = importlib.util.spec_from_file_location('postcal_p7_reader_under_test',Path(__file__).with_name('Analyze-Server15RobustnessBatch.py'))
        reader = importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
        with patch.object(p,'admit',return_value=('lock','archive','parents')) as admit,patch.object(reader.h,'native_case') as native:
            self.assertEqual(reader.parent(Path('unused'),self.value(),{},None,None),('lock','archive','parents'))
            admit.assert_called_once();native.assert_not_called()

    def test_15_changed_case069_runtime_cannot_be_promoted(self):
        value = self.value(9);value['retained_postcal_parent_evidence']['original_runtime_status'] = 'captured_failed'
        with self.assertRaises(ValueError):p.shape(value)

    def test_16_dependencies_are_part_of_native_source_closure(self):
        import robustness_native_contract as native
        for name in ('retained_postcal_p7_parent.py','retained_postcal_import.py','retained_postcal_state.py','retained_postcal_parent.py'):
            self.assertIn(binding.h.SCRIPTS+name,native.OWN)
        self.assertIn('Tests/Integration/Support/AxoneRetainedPostCalP7ParentPlan.h',native.OWN)


if __name__ == '__main__': unittest.main()
