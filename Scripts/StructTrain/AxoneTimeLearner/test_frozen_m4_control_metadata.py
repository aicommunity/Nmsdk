"""Fault boundaries for rebinding one unchanged physical control."""
from copy import deepcopy
import unittest
import frozen_m4_control_metadata as h


class FrozenControlMetadata(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(workspace_path=n, canonical_lf_bytes=1, canonical_lf_sha256='1'*64) for n in h.READERS]
        self.parent = dict(kind='axone_local_m4_observer_control_contract', protocol_id='P5-local-m4-observer-control-v3',
            expected_test_ids=[h.TEST], span_ms=25, engineering_smoke_maximum_windows=9,
            execution_limits=deepcopy(h.LIMITS), capacity_case_id='native_group_m4_control', source_records=deepcopy(self.rows),
            capacity_policy=dict(registry_directory=r'C:\Projects\nmsdk-axone-control\old'),
            historical_delay_control=dict(frozen_parameters_required=True),
            external_data_inputs=[dict(name='archive_marker', path='archive.root.json', bytes=1, sha256='3'*64),
                dict(name='group_control_capacity_policy', path='old', bytes=1, sha256='3'*64)])
        self.plan = dict(kind='axone_native_group_control_plan', parallel_workers=10,
            case_ids=['serial_0', *['parallel_'+str(i) for i in range(10)]], M=4, frequency_hz=20000, end_tick=30000,
            windows_per_case=9, baseline_manifest_sha256=h.BASELINE, execution_limits=deepcopy(h.LIMITS),
            worker_tree_memory_bytes=5*h.GIB//4, group_memory_capacity_bytes=13*h.GIB,
            coordinator_memory_bytes=h.GIB//2, minimum_free_memory_bytes=4*h.GIB, worker_maximum_wall_seconds=4200)
        self.rec = dict(bytes=400, sha256='2'*64)

    def build(self): return h.prepare(self.parent, self.plan, self.rows, self.rec, '4'*40, self.rec)

    def test_explicit_external_plan_cannot_execute(self):
        recipe, plan = self.build()
        self.assertIs(plan['runtime_execution_allowed'], False)
        self.assertEqual(recipe['external_metadata_binding']['compiled_root_commit'], h.ROOT)
        self.assertTrue(recipe['external_metadata_binding']['external_dispatcher_required'])

    def test_only_declared_metadata_changes_and_inputs_are_not_mutated(self):
        old, plan_old = deepcopy(self.parent), deepcopy(self.plan)
        recipe, plan = self.build()
        allowed = {'source_records', 'capacity_policy', 'external_data_inputs', 'external_metadata_binding'}
        self.assertEqual({k:v for k,v in recipe.items() if k not in allowed}, {k:v for k,v in old.items() if k not in allowed})
        self.assertEqual(self.parent, old); self.assertEqual(self.plan, plan_old)
        self.assertEqual(next(r for r in recipe['external_data_inputs'] if r['name']=='archive_marker'), old['external_data_inputs'][0])

    def test_changed_hash_is_explicit_and_inventory_stays_complete(self):
        self.rows[0]['canonical_lf_sha256'] = '5'*64
        recipe, _ = self.build()
        self.assertEqual(recipe['external_metadata_binding']['refreshed_source_paths'], [h.READERS[0]])
        self.assertEqual(recipe['source_records'], self.rows)

    def test_removed_source_cannot_refresh_an_incomplete_control(self):
        self.rows.pop()
        with self.assertRaises(ValueError): self.build()

    def test_duplicate_source_cannot_hide_a_reader(self):
        self.rows.append(deepcopy(self.rows[0]))
        with self.assertRaises(ValueError): self.build()

    def test_path_escape_is_rejected(self):
        self.rows.append(dict(workspace_path='../escape', canonical_lf_bytes=1, canonical_lf_sha256='1'*64))
        with self.assertRaises(ValueError): self.build()

    def test_new_source_cannot_be_silently_added(self):
        self.rows.append(dict(workspace_path='unknown.py', canonical_lf_bytes=1, canonical_lf_sha256='1'*64))
        with self.assertRaisesRegex(ValueError, 'inventory_changed'): self.build()

    def test_other_test_or_span_cannot_become_a_parity_control(self):
        for key, value in (('expected_test_ids', ['scientific_train']), ('span_ms', 50)):
            with self.subTest(key=key):
                original=self.parent[key]; self.parent[key]=value
                with self.assertRaises(ValueError): self.build()
                self.parent[key]=original

    def test_wrong_window_frequency_or_baseline_is_rejected(self):
        for key,value in (('windows_per_case', 8), ('frequency_hz', 2000), ('baseline_manifest_sha256','0'*64)):
            with self.subTest(key=key):
                original=self.plan[key]; self.plan[key]=value
                with self.assertRaises(ValueError): self.build()
                self.plan[key]=original

    def test_memory_limit_cannot_be_lowered_by_refresh(self):
        self.parent['execution_limits']['maximum_memory_bytes'] //= 2
        with self.assertRaises(ValueError): self.build()

    def test_old_pool_and_unknown_external_inputs_are_refused(self):
        self.parent['capacity_policy']['registry_directory']=h.REGISTRY
        with self.assertRaisesRegex(ValueError,'quota_reuse'): self.build()
        self.parent['capacity_policy']['registry_directory']='old'
        self.parent['external_data_inputs'].append(dict(name='unregistered'))
        with self.assertRaises(ValueError): self.build()

    def test_unpinned_producer_and_capability_are_refused(self):
        with self.assertRaises(ValueError): h.prepare(self.parent,self.plan,self.rows,self.rec,'develop',self.rec)
        self.rec['sha256']='bad'
        with self.assertRaises(ValueError): self.build()


if __name__ == '__main__': unittest.main()
