"""Pure P7 resource projection checks; no reservations or model calls."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bind_robustness_batches as b
import robustness_native_contract as native
import robustness_runtime_projection as p

SOURCE = Path(os.environ['AXONE_READER_SOURCE_ROOT'])


def fixture(name):
    family, span = b.expected_parents()[name]
    return {'kind': 'axone_robustness_frozen_parent_binding', 'schema_version': 1,
            'model_id': name, 'source_family': family, 'span_ms': span,
            'classifier_accepted_before_test': False}


def resources():
    policy = {'registry_directory': r'C:\Projects\nmsdk-axone-control\unit-P7-capacity',
              'capability_record': {'bytes': 3, 'sha256': '0'*64}}
    rows = [{'name': 'archive_marker', 'path': b.DATA+r'\archive.root.json', 'bytes': 3, 'sha256': '1'*64},
            {'name': 'P7_capacity_policy', 'path': policy['registry_directory']+r'\capability.json', 'bytes': 3, 'sha256': '0'*64}]
    return policy, rows


class ResourceProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = b.source_inputs(SOURCE)
        cls.parents = [fixture(name) for name in sorted(b.expected_parents())]
        cls.bound = b.declaration_files(cls.parents, cls.inputs)
        cls.policy, cls.rows = resources()
        cls.shared = [native.canonical_record(name, (SOURCE/name).read_bytes()) for name in native.OWN]
        cls.files = p.projection_files(cls.bound, lambda name: (SOURCE/name).read_bytes(), cls.shared,
                                       '0'*40, '1'*40, cls.policy, cls.rows)
        cls.index, cls.shards, _ = native.selectors(cls.files.__getitem__)
        cls.name = cls.shards[0]['tasks'][0]['record']['workspace_path']
        cls.condition = json.loads(cls.files[cls.name])

    def test_all_310_parents_and_16740_tasks_preserved(self):
        self.assertEqual(self.index['model_count'], 310)
        self.assertEqual(self.index['task_count'], 16740)
        self.assertEqual(len(self.shards), 66)
        self.assertEqual(len(self.files), 35599)

    def test_every_scientific_configuration_is_preserved_bytewise(self):
        for shard in self.shards:
            for task in shard['tasks']:
                value = json.loads(self.files[task['record']['workspace_path']])
                ref = value['source_condition_record'];raw = self.files[ref['workspace_path']]
                self.assertEqual(raw, self.bound[task['record']['workspace_path']])
                self.assertEqual(raw, b.encode(p.original_condition(value)))
                self.assertEqual(ref, b.record(ref['workspace_path'], raw))

    def test_all_condition_and_shard_digests_are_rebuilt(self):
        for ref, shard in zip(self.index['shards'], self.shards):
            self.assertEqual(ref, b.record(ref['workspace_path'], self.files[ref['workspace_path']]))
            for task in shard['tasks']:
                ref = task['record'];self.assertEqual(ref, b.record(ref['workspace_path'], self.files[ref['workspace_path']]))

    def test_all_66_protocols_cover_every_task_once(self):
        ids = []
        for number in range(66):
            recipe = json.loads(self.files[p.PROTOCOLS+f'shard{number:03d}.json'])
            ids.extend(native.declared_tests(recipe))
            copies = {r['workspace_path'] for r in recipe['source_records'] if r['workspace_path'].startswith(b.OUTPUT+'bound-conditions/')}
            self.assertEqual(copies, {b.OUTPUT+'bound-conditions/'+case+'.json' for case in recipe['bound_condition_ids']})
        self.assertEqual(len(ids), 16740)
        self.assertEqual(len(set(ids)), len(ids))

    def test_published_files_are_small_and_contain_no_heavy_observations(self):
        for name, raw in self.files.items():
            self.assertLessEqual(len(raw), 1024**2)
            self.assertNotIn(b'\r', raw)
            value = json.loads(raw)
            self.assertNotIn('physical_identity', value)
            self.assertNotIn('trace', value)

    def test_projection_does_not_mutate_original_binding_files(self):
        value = json.loads(self.bound[self.name])
        self.assertNotIn('execution_limits', value)
        self.assertFalse(json.loads(self.bound[b.OUTPUT+'manifest.json'])['native_resource_admission_complete'])
        self.assertEqual(len(self.bound), 17118)

    def test_resource_profile_is_not_a_measurement_or_parallel_grant(self):
        manifest = json.loads(self.files[b.OUTPUT+'manifest.json'])
        self.assertFalse(manifest['resource_profile_is_measurement'])
        self.assertFalse(manifest['native_resource_admission_complete'])
        self.assertFalse(manifest['scientific_matrix_complete'])
        self.assertFalse(p.limits()['forecast_is_measurement_of_current_condition'])
        with self.assertRaisesRegex(ValueError, 'full_matrix_requires_owned_native_group'):
            native.execution_scope(json.loads(self.files[p.PROTOCOLS+'shard000.json']), None)

    def test_engineering_parent_still_has_all_54_batches(self):
        files = b.declaration_files(self.parents[:1], self.inputs, b.ENGINEERING)
        projected = p.projection_files(files, lambda name: (SOURCE/name).read_bytes(), self.shared,
                                       '0'*40, '1'*40, self.policy, self.rows)
        index, shards, _ = native.selectors(projected.__getitem__)
        self.assertEqual(len(projected), 115)
        self.assertEqual(index['scope'], b.ENGINEERING)
        self.assertEqual(sum(len(shard['tasks']) for shard in shards), 54)
        self.assertEqual(index['model_count'], 1)

    def test_bootstrap_limits_remain_explicit_and_bounded(self):
        self.assertEqual(p.limits()['maximum_memory_bytes'], 1024**3)
        self.assertEqual(p.limits()['maximum_wall_seconds'], 86400)
        self.assertEqual(p.limits()['maximum_primary_bytes'], 8*1024**3)
        p.configuration_valid(self.condition)

    def test_published_engineering_budget_matches_runtime_limits(self):
        value = json.loads((SOURCE/(b.BASE+'resource-projection-source-v1/engineering-budget.json')).read_bytes())
        self.assertFalse(value['runtime_execution_allowed'])
        self.assertFalse(value['measured_P7_cost'])
        self.assertEqual(value['execution_limits'], p.limits())

    def test_changed_limits_refused(self):
        for key in ('maximum_wall_seconds', 'maximum_memory_bytes', 'maximum_primary_bytes', 'maximum_log_bytes'):
            value = deepcopy(self.condition);value['execution_limits'][key] -= 1
            with self.assertRaisesRegex(ValueError, 'explicit_bootstrap_ceilings'):p.configuration_valid(value)

    def test_claim_of_measured_cost_refused(self):
        value = deepcopy(self.condition);value['execution_limits']['forecast_is_measurement_of_current_condition'] = True
        with self.assertRaisesRegex(ValueError, 'explicit_bootstrap_ceilings'):p.configuration_valid(value)

    def test_changed_scientific_group_selection_refused(self):
        value = deepcopy(self.condition);value['group_indices'] = [999]
        with self.assertRaisesRegex(ValueError, 'unchanged_scientific_configuration'):p.configuration_valid(value)

    def test_changed_scientific_corpus_refused(self):
        value = deepcopy(self.condition);value['corpus_record']['sha256'] = 'f'*64
        with self.assertRaisesRegex(ValueError, 'unchanged_scientific_configuration'):p.configuration_valid(value)

    def test_changed_original_source_record_refused(self):
        value = deepcopy(self.condition);value['source_condition_record']['sha256'] = 'f'*64
        with self.assertRaisesRegex(ValueError, 'unchanged_scientific_configuration'):p.configuration_valid(value)

    def test_unknown_resource_attribute_cannot_hide_a_science_change(self):
        value = deepcopy(self.condition);value['unregistered_resource_override'] = True
        with self.assertRaisesRegex(ValueError, 'unchanged_scientific_configuration'):p.configuration_valid(value)

    def test_overbudget_or_boolean_sample_count_refused(self):
        for count in (0, 600001, True):
            value = deepcopy(self.condition);value['samples'] = count
            with self.assertRaisesRegex(ValueError, 'whole_batch_budget'):p.configuration_valid(value)

    def test_invalid_source_commit_refused(self):
        value = deepcopy(self.condition);value['binding_source_root_commit'] = 'short'
        with self.assertRaisesRegex(ValueError, 'source_commit'):p.configuration_valid(value)

    def test_capacity_registry_outside_control_refused(self):
        value = deepcopy(self.condition);value['capacity_policy']['registry_directory'] = r'C:\other'
        with self.assertRaisesRegex(ValueError, 'quantity_registry_declaration'):p.configuration_valid(value)

    def test_capacity_capability_and_external_record_must_agree(self):
        value = deepcopy(self.condition);value['capacity_policy']['capability_record']['sha256'] = 'f'*64
        with self.assertRaisesRegex(ValueError, 'external_capability_binding'):p.configuration_valid(value)

    def test_missing_or_duplicate_external_inputs_refused(self):
        for rows in (self.rows[:1], [self.rows[0], self.rows[0]]):
            value = deepcopy(self.condition);value['external_data_inputs'] = rows
            with self.assertRaisesRegex(ValueError, 'base_external_inputs'):p.configuration_valid(value)

    def test_changed_marker_path_refused(self):
        value = deepcopy(self.condition);value['external_data_inputs'][0]['path'] = r'E:\other.json'
        with self.assertRaisesRegex(ValueError, 'external_input_record'):p.configuration_valid(value)

    def test_existing_runtime_condition_cannot_be_projected_again(self):
        with self.assertRaisesRegex(ValueError, 'unmodified_bound_condition_required'):
            p.compose(self.condition, '0'*40, '1'*40, self.policy, self.rows)

    def test_undeclared_extra_original_file_is_refused(self):
        files = dict(self.bound);files[b.OUTPUT+'unregistered.json'] = b'{}'
        with self.assertRaisesRegex(ValueError, 'complete_original_binding_files'):
            p.projection_files(files, lambda name: (SOURCE/name).read_bytes(), self.shared,
                               '0'*40, '1'*40, self.policy, self.rows)

    def test_actual_scientific_source_copy_is_rechecked(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory);ref = self.condition['source_condition_record'];path = root/ref['workspace_path']
            path.parent.mkdir(parents=True);path.write_bytes(self.files[ref['workspace_path']])
            self.assertEqual(p.source_condition(root, self.condition), json.loads(self.bound[self.name]))
            path.write_bytes(path.read_bytes()+b' ')
            with self.assertRaisesRegex(ValueError, 'scientific_source_copy_changed'):p.source_condition(root, self.condition)


if __name__ == '__main__':
    unittest.main()
