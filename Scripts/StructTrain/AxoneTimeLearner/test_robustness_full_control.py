"""Full-source control generation; fixtures are not real P6 or Native proof."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_window_control as c
import robustness_native_contract as native
import robustness_runtime_projection as runtime
import test_robustness_resource_projection as rp


class FullControl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rp.ResourceProjection.setUpClass()
        cls.files = rp.ResourceProjection.files
        cls.selected = native.selectors(cls.files.__getitem__)
        cls.plan = json.loads(cls.files[c.PLAN])
        cls.recipe = json.loads(cls.files[c.CONTRACT])
        cls.tasks = [task for shard in cls.selected[1] for task in shard['tasks']]
        cls.conditions = [json.loads(cls.files[t['record']['workspace_path']]) for t in cls.tasks]
        cls.by_id = {row['id']: row for row in cls.conditions}

    def select_changed(self, *, index=None, shard=None, condition=None, raw=None):
        selected = deepcopy(self.selected)
        files = {}
        if index is not None:selected[0].update(index)
        if shard is not None:
            name = runtime.PROTOCOLS+'shard065.json'
            value = json.loads(self.files[name]);value.update(shard)
            files[name] = c.b.encode(value)
        if condition is not None or raw is not None:
            task = selected[1][-1]['tasks'][0]
            name = task['record']['workspace_path']
            if condition is not None:
                value = json.loads(self.files[name]);value.update(condition)
                files[name] = c.b.encode(value);task['record'] = c.b.record(name, files[name])
            else:files[name] = raw
        return c.select_control(lambda name: files[name] if name in files else self.files[name], selected)

    def test_control_and_scientific_groups_share_the_full_source_index(self):
        self.assertEqual(self.plan['source_scope'], c.b.FULL)
        self.assertEqual((self.plan['source_model_count'], self.plan['source_task_count']), (310, 16740))
        ref = self.plan['source_index_record']
        self.assertEqual(ref, c.b.record(c.b.OUTPUT+'index.json', self.files[c.b.OUTPUT+'index.json']))

    def test_global_maximum_is_selected_from_all_16740_conditions(self):
        expected = max(self.conditions, key=lambda x: (x['samples'], x['root_windows'], x['id']))
        self.assertEqual(self.plan['controlled_condition_id'], expected['id'])
        self.assertEqual((self.plan['samples_per_case'], self.plan['windows_per_case']),
                         (expected['samples'], expected['root_windows']))

    def test_selected_recipe_really_contains_the_global_winner(self):
        path = self.plan['native_parent_protocol_record']['workspace_path']
        recipe = json.loads(self.files[path])
        self.assertIn(self.plan['controlled_condition_id'], recipe['bound_condition_ids'])
        self.assertGreater(recipe['shard_index'], 0)
        self.assertEqual(recipe['scope'], c.b.FULL)

    def test_all_310_parents_and_five_spans_are_candidates(self):
        models = {row['model_id'] for row in self.conditions}
        self.assertEqual(models, set(c.b.expected_parents()))
        self.assertEqual({c.b.expected_parents()[name][1] for name in models}, {25, 50, 100, 200, 480})

    def test_scientific_queue_keeps_1674_groups_and_no_control_aliases(self):
        index = json.loads(self.files[c.b.BASE+'window-group-plan-v1/index.json'])
        tasks = [task for ref in index['groups'] for task in
                 json.loads(self.files[ref['workspace_path']])['tasks']]
        self.assertEqual(len(tasks), 16740)
        self.assertEqual({row['case_id'] for row in tasks}, set(self.by_id))
        self.assertFalse(set(c.CASES) & {row['case_id'] for row in tasks})

    def test_full_control_remains_exactly_eleven_engineering_cases(self):
        self.assertEqual(c.declared_tests(self.recipe), [c.PREFIX+case for case in c.CASES])
        self.assertIs(self.recipe['engineering_only'], True)
        self.assertEqual(self.recipe['primary_scientific_replicates'], 0)

    def test_control_recipe_is_not_a_primary_scientific_recipe(self):
        with self.assertRaises(ValueError):native.declared_tests(self.recipe)

    def test_primary_condition_has_no_control_alias_or_changed_physical_id(self):
        row = self.by_id[self.plan['controlled_condition_id']]
        original = self.files[row['source_condition_record']['workspace_path']]
        self.assertEqual(original, c.b.encode(runtime.original_condition(row)))
        self.assertNotIn('control_case_id', row)
        self.assertEqual(self.plan['same_physical_run_id_for_all_aliases'], row['id'])

    def test_plan_and_recipe_references_match_actual_published_bytes(self):
        for ref in [self.recipe['control_plan_record'], self.plan['condition_record'],
                    self.plan['native_parent_protocol_record']]:
            self.assertEqual(ref, c.b.record(ref['workspace_path'], self.files[ref['workspace_path']]))

    def test_selected_shard_and_shared_cpp_are_declared_dependencies(self):
        refs = {r['workspace_path'] for r in self.recipe['source_records']}
        self.assertIn(self.plan['native_parent_protocol_record']['workspace_path'], refs)
        self.assertTrue(set(native.OWN+c.CODE) <= refs)

    def test_incomplete_full_model_count_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'complete_source_scope'):
            self.select_changed(index={'model_count': 309})

    def test_incomplete_full_task_count_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'complete_source_scope'):
            self.select_changed(index={'task_count': 16739})

    def test_late_recipe_cannot_borrow_another_shard_number(self):
        with self.assertRaisesRegex(ValueError, 'source_shard_recipe'):
            self.select_changed(shard={'shard_index': 0})

    def test_changed_bytes_in_nonselected_late_condition_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'condition_bytes'):
            self.select_changed(raw=b'{}')

    def test_wrong_schema_in_nonselected_late_condition_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'selected_source_condition'):
            self.select_changed(condition={'schema_version': 2})

    def test_wrong_parent_in_nonselected_late_condition_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'selected_source_condition'):
            self.select_changed(condition={'model_id': 'other'})

    def test_recipe_source_scope_cannot_use_boolean_counts(self):
        for key in ('source_model_count', 'source_task_count'):
            changed = deepcopy(self.recipe);changed[key] = True
            with self.assertRaisesRegex(ValueError, 'source_scope_not_scientific_admission'):
                c.declared_tests(changed)

    def test_engineering_scope_still_selects_one_of_its_54_batches(self):
        model = sorted(c.b.expected_parents())[0]
        bound = c.b.declaration_files([rp.fixture(model)], rp.ResourceProjection.inputs, c.b.ENGINEERING)
        files = runtime.projection_files(bound, lambda name: (rp.SOURCE/name).read_bytes(),
            rp.ResourceProjection.shared, '0'*40, '1'*40, *rp.resources())
        plan = json.loads(files[c.PLAN])
        self.assertEqual((plan['source_scope'], plan['source_model_count'], plan['source_task_count']),
                         (c.b.ENGINEERING, 1, 54))
        self.assertTrue(plan['controlled_condition_id'].startswith(model+'__'))
        self.assertEqual(len(files), 115)

    def test_full_source_does_not_relax_serial_or_parallel_ownership(self):
        c.execution_scope(self.recipe, c.PREFIX+'serial_0', None)
        with self.assertRaisesRegex(ValueError, 'serial_or_owned_ten_group'):
            c.execution_scope(self.recipe, c.PREFIX+'parallel_0', None)
        with self.assertRaisesRegex(ValueError, 'serial_or_owned_ten_group'):
            c.execution_scope(self.recipe, c.PREFIX+'serial_0', object())

    def test_full_projection_has_only_two_added_control_files_within_git_limit(self):
        self.assertEqual(len(self.files), 35601)
        self.assertTrue(all(0 < len(self.files[name]) <= 1024**2 for name in (c.PLAN, c.CONTRACT)))


if __name__ == '__main__':
    unittest.main()
