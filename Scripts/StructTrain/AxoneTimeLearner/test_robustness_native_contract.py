"""Source-only Native recipe checks; no fake parent may launch a model."""
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
SOURCE = Path(os.environ['AXONE_READER_SOURCE_ROOT'])
sys.path.insert(0, str(SOURCE))
import bind_robustness_batches as binding
import robustness_native_contract as p
import robustness_runtime_projection as runtime
from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import guarded_selection

spec = importlib.util.spec_from_file_location('P7_gate_under_test', Path(__file__).with_name('Run-Server15NativeGate.py'))
gate = importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)


def fixture(name):
    family, span = binding.expected_parents()[name]
    return {'kind': 'axone_robustness_frozen_parent_binding', 'schema_version': 1,
            'model_id': name, 'source_family': family, 'span_ms': span,
            'classifier_accepted_before_test': False}


def loader(files):
    # Bound declarations live only in memory. Original scientific inputs are
    # read from the exact published source projection, without inventing copies.
    def load(name):
        return files[name] if name in files else (SOURCE/name).read_bytes()
    return load


class NativeRecipes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = binding.declaration_files([fixture(name) for name in sorted(binding.expected_parents())], binding.source_inputs(SOURCE))
        cls.shared = [p.canonical_record(name, (SOURCE/name).read_bytes()) for name in p.OWN]
        cls.selection = p.selectors(cls.files.__getitem__)
        cls.recipes = [p.recipe(loader(cls.files), cls.shared, index, cls.selection) for index in range(66)]
        cls.first = cls.recipes[0]
        name = cls.first['bound_condition_ids'][0]
        policy = {'registry_directory': r'C:\Projects\nmsdk-axone-control\unit-P7-capacity',
                  'capability_record': {'bytes': 3, 'sha256': '0'*64}}
        rows = [{'name': 'archive_marker', 'path': binding.DATA+r'\archive.root.json', 'bytes': 3, 'sha256': '1'*64},
                {'name': 'P7_capacity_policy', 'path': policy['registry_directory']+r'\capability.json', 'bytes': 3, 'sha256': '0'*64}]
        cls.condition = runtime.compose(json.loads(cls.files[p.OUTPUT+'conditions/'+name+'.json']), '0'*40, '1'*40, policy, rows)

    def test_all_16740_tasks_once_across_66_contracts(self):
        ids = [case for recipe in self.recipes for case in p.declared_tests(recipe)]
        self.assertEqual(len(ids), 16740)
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(set(ids), {p.PREFIX+name+f'__batch{i:03d}' for name in binding.expected_parents() for i in range(54)})

    def test_every_contract_is_bounded_and_below_1MiB(self):
        for recipe in self.recipes:
            self.assertLessEqual(len(json.dumps(recipe).encode()), 1024**2)
            self.assertTrue(0 < len(recipe['expected_test_ids']) <= 256)
            self.assertTrue(recipe['recipe_is_not_resource_or_parallel_admission'])

    def test_recipe_dependency_sets_do_not_accumulate_previous_shards(self):
        for recipe in self.recipes:
            conditions = {r['workspace_path'] for r in recipe['source_records'] if r['workspace_path'].startswith(p.OUTPUT+'conditions/')}
            self.assertEqual(conditions, {p.OUTPUT+'conditions/'+case+'.json' for case in recipe['bound_condition_ids']})

    def test_shared_scientific_sources_are_read_once_per_recipe(self):
        calls = {}
        actual = loader(self.files)
        def load(name):
            calls[name] = calls.get(name, 0)+1
            return actual(name)
        p.recipe(load, self.shared, 0)
        self.assertTrue(all(count == 1 for name, count in calls.items() if not name.startswith(p.OUTPUT+'shards/')))
        self.assertEqual(calls[self.condition['corpus_record']['workspace_path']], 1)

    def test_repeated_path_with_changed_reference_is_refused_even_when_cached(self):
        selected = deepcopy(self.selection);files = dict(self.files)
        task = selected[1][0]['tasks'][1];name = task['record']['workspace_path']
        value = json.loads(files[name]);value['corpus_record']['sha256'] = '0'*64
        files[name] = binding.encode(value);task['record'] = binding.record(name, files[name])
        with self.assertRaisesRegex(ValueError, 'inconsistent_source_reference'):
            p.recipe(loader(files), self.shared, 0, selected)

    def test_all_selector_shards_and_exact_code_are_declared(self):
        for recipe in self.recipes:
            refs = {r['workspace_path']: r for r in recipe['source_records']}
            self.assertTrue(set(p.OWN) <= set(refs))
            self.assertEqual(sum(name.startswith(p.OUTPUT+'shards/') for name in refs), 66)
            self.assertEqual(refs[p.OUTPUT+'index.json'], p.canonical_record(p.OUTPUT+'index.json', self.files[p.OUTPUT+'index.json']))

    def test_native_gate_dispatches_new_contract(self):
        self.assertEqual(gate.declared_tests(self.first, '', 'all'), self.first['expected_test_ids'])

    def test_existing_native_protocol_counts_unchanged(self):
        for kind in ('axone_main_evaluation_contract', 'axone_all_spans_local_m4_evaluation_contract',
                     'axone_conduction_operating_envelope_runtime_contract'):
            ids = ['declared_'+str(i) for i in range(gate.OBSERVATION_COUNTS[kind])]
            recipe = {'kind': kind, 'schema_version': 1, 'expected_test_ids': ids}
            self.assertEqual(gate.declared_tests(recipe, '', 'all'), ids)
            with self.assertRaises(RuntimeError):gate.declared_tests(dict(recipe, expected_test_ids=ids[:-1]), '', 'all')

    def test_selected_condition_is_guarded(self):
        guarded_selection(self.first, self.condition, p.PREFIX+self.condition['id'])

    def test_another_condition_cannot_borrow_selection(self):
        with self.assertRaisesRegex(ValueError, 'guarded_condition_selection'):
            guarded_selection(self.first, self.condition, self.first['expected_test_ids'][1])

    def test_changed_archive_or_data_root_refused(self):
        for change in ({'archive_id': 'other'}, {'data_root': r'C:\data'}, {'schema_version': True}):
            with self.assertRaisesRegex(ValueError, 'guarded_condition_selection'):
                guarded_selection(self.first, dict(self.condition, **change), p.PREFIX+self.condition['id'])

    def test_source_configuration_cannot_execute(self):
        with self.assertRaisesRegex(ValueError, 'guarded_condition_selection'):
            guarded_selection(self.first, dict(self.condition, runtime_execution_allowed=False), p.PREFIX+self.condition['id'])
        with self.assertRaises(RuntimeError):gate.require_executable_recipe(dict(self.first, runtime_execution_allowed=False))

    def test_full_scope_cannot_run_serially(self):
        with self.assertRaisesRegex(ValueError, 'full_matrix_requires_owned_native_group'):
            p.execution_scope(self.first, None)

    def test_unqualified_parallel_ticket_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'parallel_group_not_yet_admitted'):
            p.execution_scope(self.first, object())

    def test_engineering_scope_needs_only_one_real_parent_but_not_fake_admission(self):
        files = binding.declaration_files([fixture(sorted(binding.expected_parents())[0])], binding.source_inputs(SOURCE), binding.ENGINEERING)
        recipe = p.recipe(loader(files), self.shared, 0)
        self.assertEqual(len(p.declared_tests(recipe)), 54)
        p.execution_scope(recipe, None)
        with self.assertRaisesRegex(ValueError, 'parallel_group_not_yet_admitted'):p.execution_scope(recipe, object())
        self.assertEqual(recipe['scope'], binding.ENGINEERING)

    def test_wrong_protocol_scope_and_partition_refused(self):
        for change in ({'kind': 'other'}, {'protocol_id': 'other'}, {'scope': 'success-only'}, {'schema_version': True}):
            with self.assertRaisesRegex(ValueError, 'recipe_scope'):p.declared_tests(dict(self.first, **change))
        with self.assertRaisesRegex(ValueError, 'recipe_scope'):p.declared_tests(self.first, 'tree')

    def test_oversized_or_duplicate_or_changed_test_inventory_refused(self):
        for ids in (self.first['bound_condition_ids']+[self.first['bound_condition_ids'][0]],
                    self.first['bound_condition_ids']*2, list(reversed(self.first['bound_condition_ids']))):
            with self.assertRaises(ValueError):p.declared_tests(dict(self.first, bound_condition_ids=ids))
        with self.assertRaises(ValueError):p.declared_tests(dict(self.first, expected_test_ids=[]))

    def test_changed_total_inventory_or_boolean_count_refused(self):
        for change in ({'model_count': 10}, {'total_task_count': 54}, {'shard_count': 1}, {'shard_index': True}):
            with self.assertRaisesRegex(ValueError, 'declared_total_scope'):p.declared_tests(dict(self.first, **change))

    def test_missing_or_duplicate_code_dependency_refused(self):
        for refs in ([r for r in self.first['source_records'] if r['workspace_path'] != p.OWN[0]],
                     self.first['source_records']+[self.first['source_records'][0]]):
            with self.assertRaisesRegex(ValueError, 'declared_dependencies'):p.declared_tests(dict(self.first, source_records=refs))

    def test_malformed_source_hash_refused(self):
        value = deepcopy(self.first);value['source_records'][0]['canonical_lf_sha256'] = 'x'*64
        with self.assertRaisesRegex(ValueError, 'source_record_type'):p.declared_tests(value)

    def test_mutated_shard_refused(self):
        files = dict(self.files);name = self.selection[0]['shards'][0]['workspace_path'];files[name] += b' '
        with self.assertRaisesRegex(ValueError, 'shard_bytes'):p.selectors(files.__getitem__)

    def test_mutated_condition_refused(self):
        files = dict(self.files);name = p.OUTPUT+'conditions/'+self.condition['id']+'.json';files[name] += b' '
        with self.assertRaisesRegex(ValueError, 'source_member_bytes'):p.recipe(loader(files), self.shared, 0)

    def test_missing_dependency_inventory_refused_by_generator(self):
        with self.assertRaisesRegex(ValueError, 'exact_code_dependency_inventory'):
            p.recipe(loader(self.files), self.shared[:-1], 0)

    def test_external_inputs_collapse_identical_paths_only(self):
        a = {'name': 'marker', 'path': r'E:\data\archive.root.json', 'bytes': 3, 'sha256': '0'*64}
        b = dict(a, name='P7_marker', path=r'e:\DATA\archive.root.json')
        self.assertEqual(p.merge_external_inputs([a], [b]), [a])
        with self.assertRaisesRegex(ValueError, 'external_input_changed'):p.merge_external_inputs([a], [dict(b, bytes=4)])
        with self.assertRaisesRegex(ValueError, 'external_input_name_collision'):p.merge_external_inputs([a], [dict(a, path=r'E:\other.json')])


if __name__ == '__main__':
    unittest.main()
