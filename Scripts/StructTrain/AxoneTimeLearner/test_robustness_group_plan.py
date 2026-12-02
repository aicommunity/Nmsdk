"""Full 310-parent schedule and aggregate-budget fixtures; no model admission."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_group_plan as p
import robustness_runtime_projection as runtime
import robustness_native_contract as native
import test_robustness_resource_projection as rp

b = runtime.b
BASE = b.BASE+'window-group-plan-v1/'


class GroupPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rp.ResourceProjection.setUpClass()
        cls.files = dict(rp.ResourceProjection.files)
        published_profile = b.BASE+'group-plan-source-v1/profile.json'
        cls.files[published_profile] = (rp.SOURCE/published_profile).read_bytes()
        cls.index = json.loads(cls.files[BASE+'index.json'])
        cls.groups = [json.loads(cls.files[ref['workspace_path']]) for ref in cls.index['groups']]
        cls.group = cls.groups[0]
        cls.tasks = [task for group in cls.groups for task in group['tasks']]
        cls.ids = [task['case_id'] for task in cls.tasks]
        cls.selected = native.selectors(cls.files.__getitem__)

    def test_exactly_1674_groups_of_ten(self):
        self.assertEqual(self.index['group_count'], 1674)
        self.assertEqual(len(self.groups), 1674)
        self.assertTrue(all(len(group['tasks']) == 10 for group in self.groups))

    def test_every_one_of_16740_primary_conditions_occurs_once(self):
        self.assertEqual(len(self.ids), 16740)
        self.assertEqual(self.ids, sorted(set(self.ids)))
        self.assertEqual(set(self.ids), {model+f'__batch{i:03d}' for model in b.expected_parents() for i in range(54)})

    def test_all_310_parents_and_five_spans_survive_without_success_filter(self):
        models = {case.rsplit('__', 1)[0] for case in self.ids}
        self.assertEqual(models, set(b.expected_parents()))
        self.assertEqual({span: sum(b.expected_parents()[model][1] == span for model in models)
                          for span in b.SPANS}, {span: 62 for span in b.SPANS})

    def test_every_group_reference_matches_exact_bytes(self):
        for ref in self.index['groups']:
            self.assertEqual(ref, b.record(ref['workspace_path'], self.files[ref['workspace_path']]))

    def test_every_condition_and_protocol_reference_matches_exact_bytes(self):
        for task in self.tasks:
            for key in ('condition_record', 'protocol_record'):
                ref = task[key]
                self.assertEqual(ref, b.record(ref['workspace_path'], self.files[ref['workspace_path']]))

    def test_group_can_cross_the_256_case_recipe_boundary(self):
        paths = {task['protocol_record']['workspace_path'] for task in self.groups[25]['tasks']}
        self.assertEqual(paths, {runtime.PROTOCOLS+'shard000.json', runtime.PROTOCOLS+'shard001.json'})

    def test_each_worker_selects_the_recipe_that_contains_its_case(self):
        recipes = {path: json.loads(self.files[path])
                   for path in {task['protocol_record']['workspace_path'] for task in self.tasks}}
        for task in self.tasks:
            self.assertIn(task['case_id'], recipes[task['protocol_record']['workspace_path']]['bound_condition_ids'])

    def test_group_declarations_never_authorize_execution_or_claim_completion(self):
        self.assertIs(self.index['runtime_execution_allowed'], False)
        self.assertIs(self.index['scientific_matrix_complete'], False)
        self.assertIs(self.index['resources_reserved'], False)
        self.assertTrue(all(group['runtime_execution_allowed'] is False and
                            group['parent_and_control_admission_complete'] is False for group in self.groups))

    def test_all_1675_published_plan_files_fit_the_one_MiB_limit(self):
        selected = [raw for name, raw in self.files.items() if name.startswith(BASE)]
        self.assertEqual(len(selected), 1675)
        self.assertTrue(all(len(raw) <= 1024**2 for raw in selected))

    def test_engineering_parent_is_not_relabelled_as_the_full_matrix(self):
        bound = b.declaration_files([rp.fixture(sorted(b.expected_parents())[0])], rp.ResourceProjection.inputs, b.ENGINEERING)
        files = runtime.projection_files(bound, lambda name: (rp.SOURCE/name).read_bytes(), rp.ResourceProjection.shared,
            '0'*40, '1'*40, *rp.resources())
        self.assertEqual(len(files), 113)
        self.assertFalse(any(name.startswith(BASE) for name in files))

    def test_reuse_keeps_group_identity_and_all_other_members(self):
        case = self.group['tasks'][0]['case_id'];value = p.pending(self.group, [case])
        self.assertEqual(value['declared_group_id'], self.group['id'])
        self.assertEqual(len(value['pending_tasks']), 9)
        self.assertEqual(value['reuse_requested_case_ids'], [case])
        self.assertFalse(value['reuse_evidence_verified'])

    def test_all_reused_group_requests_no_new_native_or_runtime_bytes(self):
        value = p.pending(self.group, [row['case_id'] for row in self.group['tasks']])
        result = p.budget(value, 123)
        self.assertEqual(result['workers'], 0)
        self.assertEqual(result['total_new_quantity_bytes'], 0)
        self.assertEqual(result['required_available_memory_bytes'], 0)

    def test_foreign_reuse_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'reused_case_inventory'):p.pending(self.group, ['unknown'])

    def test_duplicate_reuse_is_rejected(self):
        case = self.group['tasks'][0]['case_id']
        with self.assertRaisesRegex(ValueError, 'reused_case_inventory'):p.pending(self.group, [case, case])

    def test_full_ten_memory_budget_counts_all_worker_trees_and_coordinator(self):
        value = p.budget(p.pending(self.group), 123)
        self.assertEqual(value['whole_group_memory_bytes'], 20*p.GIB+p.GIB//2)
        self.assertEqual(value['required_available_memory_bytes'], 24*p.GIB+p.GIB//2)
        self.assertEqual(value['logical_processors_required'], 10)

    def test_quantity_includes_native_readers_metadata_and_retained_runtime_copies(self):
        size = 123456;value = p.budget(p.pending(self.group), size)
        self.assertEqual(value['native_quantity_bytes'], 90*p.GIB)
        self.assertEqual(value['reader_quantity_bytes'], 10*p.META)
        self.assertEqual(value['retained_runtime_quantity_bytes'], 10*size)
        self.assertEqual(value['total_new_quantity_bytes'], 90*p.GIB+11*p.META+10*size)
        self.assertEqual(value['required_free_disk_bytes'], value['total_new_quantity_bytes']+64*p.GIB)

    def test_partial_group_does_not_reserve_or_run_the_reused_primary(self):
        case = self.group['tasks'][0]['case_id']
        value = p.budget(p.pending(self.group, [case]), 123)
        self.assertEqual(value['workers'], 9)
        self.assertEqual(value['native_quantity_bytes'], 81*p.GIB)
        self.assertEqual(value['retained_runtime_quantity_bytes'], 9*123)

    def test_prospective_memory_and_capacity_are_not_reported_as_observations(self):
        value = p.budget(p.pending(self.group), 123)
        for key in ('runtime_execution_allowed','is_measured_cost','capacity_reserved','OS_resources_observed','native_group_admitted'):
            self.assertIs(value[key], False)
        self.assertIs(self.index['profile']['is_measured_profile'], False)
        published = json.loads((rp.SOURCE/(b.BASE+'group-plan-source-v1/profile.json')).read_bytes())
        self.assertEqual(published['profile'], p.profile())
        self.assertIs(published['runtime_execution_allowed'], False)

    def test_invalid_or_boolean_runtime_size_is_rejected(self):
        for size in (True, 0, -1, 17*p.GIB):
            with self.assertRaisesRegex(ValueError, 'runtime_copy_bytes'):p.budget(p.pending(self.group), size)

    def test_changed_native_profile_requires_separate_admission(self):
        group = deepcopy(self.group);group['tasks'][0]['execution_limits']['maximum_memory_bytes'] = 2*p.GIB
        with self.assertRaisesRegex(ValueError, 'explicit_native_resource_profile'):p.budget(p.pending(group), 123)

    def test_dropping_an_unreused_member_is_rejected(self):
        value = p.pending(self.group);value['pending_tasks'].pop()
        with self.assertRaisesRegex(ValueError, 'preserves_every_unreused_member'):p.budget(value, 123)

    def test_corrupted_condition_bytes_are_rejected(self):
        files = dict(self.files);files[self.tasks[0]['condition_record']['workspace_path']] += b' '
        with self.assertRaisesRegex(ValueError, 'condition_bytes'):p.declaration_files(files.__getitem__, self.selected)

    def test_corrupted_scientific_source_copy_is_rejected(self):
        files = dict(self.files);condition = json.loads(files[self.tasks[0]['condition_record']['workspace_path']])
        files[condition['source_condition_record']['workspace_path']] += b' '
        with self.assertRaisesRegex(ValueError, 'scientific_source_copy'):p.declaration_files(files.__getitem__, self.selected)

    def test_recipe_with_a_missing_declared_member_is_rejected(self):
        files = dict(self.files);path = self.tasks[0]['protocol_record']['workspace_path']
        recipe = json.loads(files[path]);recipe['bound_condition_ids'] = recipe['bound_condition_ids'][1:]
        recipe['expected_test_ids'] = recipe['expected_test_ids'][1:];files[path] = b.encode(recipe)
        with self.assertRaisesRegex(ValueError, 'shard_recipe_inventory'):p.declaration_files(files.__getitem__, self.selected)

    def test_missing_condition_file_is_rejected(self):
        files = dict(self.files);del files[self.tasks[0]['condition_record']['workspace_path']]
        with self.assertRaises(KeyError):p.declaration_files(files.__getitem__, self.selected)

    def test_unpublished_or_wrong_group_shape_is_rejected(self):
        for change in ({'runtime_execution_allowed': True}, {'ordinal': True}, {'tasks': self.group['tasks'][:9]}):
            with self.assertRaises(ValueError):p.pending(dict(self.group, **change))


if __name__ == '__main__':
    unittest.main()
