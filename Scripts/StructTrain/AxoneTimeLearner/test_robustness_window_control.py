"""Control declarations and parity math; synthetic summaries admit no Native."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_window_control as c
import robustness_native_contract as native
import robustness_runtime_projection as runtime
import test_robustness_resource_projection as rp


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
    module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


reader = load('P7_control_reader_under_test', 'Analyze-Server15RobustnessWindowControl.py')
gate = load('P7_control_gate_under_test', 'Run-Server15NativeGate.py')


def summaries():
    rows = {}
    for ordinal, case in enumerate(c.CASES):
        rows[case] = {'kind': reader.KIND, 'analysis_complete': True, 'native_execution_verified': True,
            'engineering_only': True, 'primary_scientific_replicates': 0, 'models_executed': False,
            'case_id': case, 'controlled_condition_id': 'span25_uniform_managed__batch000',
            'source_commit': '0'*40, 'P6_native_manifest_sha256': '1'*64,
            'P6_analysis_manifest_sha256': '2'*64, 'runtime_content_sha256': '3'*64,
            'actual_windows': 1, 'actual_samples': 100,
            'raw_artifact_fingerprints': [{'path': 'window0.csv.qcf1', 'raw_bytes': 123, 'raw_sha256': '4'*64}],
            'process': {'closed_process_and_actual_loaded_file_bytes_verified': True,
                'process_times': {'creation_filetime': '10' if ordinal == 0 else str(30+ordinal),
                                  'exit_filetime': '20' if ordinal == 0 else str(100+ordinal)}}}
    return rows


class WindowControl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = c.b
        cls.inputs = b.source_inputs(rp.SOURCE)
        cls.model = sorted(name for name, (family, span) in b.expected_parents().items() if family == 'P5' and span == 25)[0]
        bound = b.declaration_files([rp.fixture(cls.model)], cls.inputs, b.ENGINEERING)
        shared = [native.canonical_record(name, (rp.SOURCE/name).read_bytes()) for name in native.OWN]
        cls.files = runtime.projection_files(bound, lambda name: (rp.SOURCE/name).read_bytes(), shared,
                                             '0'*40, '1'*40, *rp.resources())
        cls.plan = json.loads(cls.files[c.PLAN]);cls.recipe = json.loads(cls.files[c.CONTRACT])
        cls.condition = json.loads(cls.files[cls.plan['condition_record']['workspace_path']])

    def test_exactly_one_serial_and_ten_parallel_declared_cases(self):
        self.assertEqual(self.plan['case_ids'], ['serial_0', *['parallel_'+str(i) for i in range(10)]])
        self.assertEqual(gate.declared_tests(self.recipe, '', 'all'), [c.PREFIX+case for case in c.CASES])

    def test_all_eleven_aliases_use_the_same_real_condition_reference(self):
        self.assertEqual(self.plan['controlled_condition_id'], self.condition['id'])
        self.assertEqual(self.condition['model_id'], self.model)
        self.assertEqual(self.plan['same_physical_run_id_for_all_aliases'], self.condition['id'])

    def test_heaviest_whole_batch_is_chosen_from_all_54(self):
        _, shards, _ = native.selectors(self.files.__getitem__)
        conditions = [json.loads(self.files[row['record']['workspace_path']]) for row in shards[0]['tasks']]
        expected = max(conditions, key=lambda row: (row['samples'], row['root_windows'], row['id']))
        self.assertEqual(self.condition, expected)
        self.assertEqual(self.plan['samples_per_case'], expected['samples'])
        self.assertEqual(self.plan['windows_per_case'], expected['root_windows'])

    def test_original_scientific_configuration_is_not_modified_for_control_aliases(self):
        source = self.files[self.condition['source_condition_record']['workspace_path']]
        self.assertEqual(source, c.b.encode(runtime.original_condition(self.condition)))
        self.assertNotIn('control_case_id', self.condition)

    def test_plan_and_original_recipe_records_are_exact(self):
        for ref in (self.recipe['control_plan_record'], self.plan['native_parent_protocol_record'], self.plan['condition_record']):
            self.assertEqual(ref, c.b.record(ref['workspace_path'], self.files[ref['workspace_path']]))

    def test_control_recipe_declares_shared_model_executor_and_own_reader(self):
        names = {row['workspace_path'] for row in self.recipe['source_records']}
        self.assertTrue(set(native.OWN+c.CODE+[c.PLAN]) <= names)
        self.assertIn('Tests/Integration/Support/AxoneRobustnessWindow.inc', names)

    def test_boolean_scientific_replicate_count_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'recipe_scope'):
            c.declared_tests(dict(self.recipe, primary_scientific_replicates=False))

    def test_missing_or_additional_control_alias_is_rejected(self):
        for ids in (self.recipe['expected_test_ids'][:-1], self.recipe['expected_test_ids']+['extra']):
            with self.assertRaisesRegex(ValueError, 'all_eleven_cases'):c.declared_tests(dict(self.recipe, expected_test_ids=ids))

    def test_undeclared_reader_cannot_be_used(self):
        recipe = deepcopy(self.recipe);recipe['source_records'] = [row for row in recipe['source_records']
            if row['workspace_path'] != c.b.h.SCRIPTS+'Analyze-Server15RobustnessWindowControl.py']
        with self.assertRaisesRegex(ValueError, 'code_and_plan_dependencies'):c.declared_tests(recipe)

    def test_foreign_physical_condition_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'selected_alias_or_parent'):
            c.condition_valid(self.recipe, dict(self.condition, id='other'), c.PREFIX+'serial_0')

    def test_serial_control_uses_the_exclusive_single_native_path(self):
        self.assertIsNone(c.execution_scope(self.recipe, c.PREFIX+'serial_0', None))

    def test_serial_control_cannot_borrow_a_parallel_ticket(self):
        with self.assertRaisesRegex(ValueError, 'serial_or_owned_ten_group'):
            c.execution_scope(self.recipe, c.PREFIX+'serial_0', object())

    def test_parallel_control_requires_an_owned_group_ticket(self):
        for case in c.CASES[1:]:
            with self.assertRaisesRegex(ValueError, 'serial_or_owned_ten_group'):
                c.execution_scope(self.recipe, c.PREFIX+case, None)

    def test_ticket_presence_check_is_not_ticket_or_native_admission(self):
        self.assertIsNone(c.execution_scope(self.recipe, c.PREFIX+'parallel_0', object()))
        # Actual ticket bytes, registered outer Job and owner are checked by
        # common._admit on Windows, not by this pure request-shape function.

    def test_nine_or_reordered_parallel_slots_are_rejected_before_ticket_creation(self):
        for cases in (c.CASES[1:-1], list(reversed(c.CASES[1:]))):
            with self.assertRaisesRegex(ValueError, 'exact_ten_parallel_slots'):
                c.prepare_tickets(None, {'workers': [{'case_id': case} for case in cases]}, {})

    def test_control_recipe_cannot_be_presented_as_a_primary_scientific_recipe(self):
        with self.assertRaises(ValueError):native.declared_tests(self.recipe)

    def test_control_files_fit_git_limit_and_claim_zero_scientific_replicates(self):
        self.assertEqual(len(self.files), 115)
        self.assertTrue(all(len(self.files[name]) <= 1024**2 for name in (c.PLAN, c.CONTRACT)))
        self.assertEqual(self.plan['primary_scientific_replicates'], 0)
        self.assertIs(self.plan['engineering_only'], True)

    def test_fingerprints_compare_raw_bytes_independent_of_compression_metadata(self):
        row = {'path': 'window0.csv.qcf1', 'raw_bytes': 123, 'raw_sha256': '4'*64, 'stored_bytes': 12}
        self.assertEqual(reader.fingerprints({'artifacts': [row]}),
                         [{k: row[k] for k in ('path', 'raw_bytes', 'raw_sha256')}])

    def test_duplicate_or_invalid_fingerprint_is_rejected(self):
        row = {'path': 'a', 'raw_bytes': 1, 'raw_sha256': '4'*64}
        for rows in ([row, row], [dict(row, raw_sha256='wrong')], []):
            with self.assertRaises(ValueError):reader.fingerprints({'artifacts': rows})

    def test_parity_math_requires_serial_then_ten_overlap_but_grants_no_execution(self):
        result = reader.parity(summaries())
        self.assertIs(result['all_physical_artifact_bytes_equal'], True)
        self.assertIs(result['all_ten_native_intervals_overlap'], True)
        self.assertIs(result['native_group_execution_authorized'], False)

    def test_parity_requires_every_one_of_eleven_cases(self):
        rows = summaries();del rows['parallel_9']
        with self.assertRaisesRegex(ValueError, 'parity_eleven_cases'):reader.parity(rows)

    def test_changed_physical_bytes_parent_or_runtime_is_rejected(self):
        for key in ('raw_artifact_fingerprints', 'P6_native_manifest_sha256', 'runtime_content_sha256'):
            rows = summaries();rows['parallel_3'][key] = [] if key == 'raw_artifact_fingerprints' else 'f'*64
            with self.assertRaises(ValueError):reader.parity(rows)

    def test_missing_native_overlap_is_rejected(self):
        rows = summaries();rows['parallel_9']['process']['process_times'] = {'creation_filetime': '1000', 'exit_filetime': '2000'}
        with self.assertRaisesRegex(ValueError, 'ten_overlap'):reader.parity(rows)

    def test_serial_overlapping_parallel_phase_is_rejected(self):
        rows = summaries();rows['serial_0']['process']['process_times']['exit_filetime'] = '40'
        with self.assertRaisesRegex(ValueError, 'ten_overlap'):reader.parity(rows)

    def test_boolean_times_unclosed_process_or_scientific_scope_is_rejected(self):
        for mode in ('time', 'closure', 'science'):
            rows = summaries()
            if mode == 'time':rows['parallel_0']['process']['process_times']['creation_filetime'] = True
            elif mode == 'closure':rows['parallel_0']['process']['closed_process_and_actual_loaded_file_bytes_verified'] = False
            else:rows['parallel_0']['primary_scientific_replicates'] = 1
            with self.assertRaises(ValueError):reader.parity(rows)


if __name__ == '__main__':
    unittest.main()
