"""Private tests of the new310 boundary, never admission of invented archives."""
import copy
from contextlib import ExitStack
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import accounted_compute_handoff as handoff
import robustness_compute_guard as compute
import bind_robustness_batches as bindings
import robustness_native_contract as native
import robustness_runtime_projection as runtime
from test_accounted_parent_publication import fixture as publication_fixture

SOURCE = Path(os.environ['AXONE_READER_SOURCE_ROOT'])


def reference(): return publication_fixture()[0]
def physical(): return dict(path=str(handoff.authoring.PUBLICATION), bytes=100, sha256='d'*64)
def legacy(): return json.loads((SOURCE/handoff.PRED).read_bytes())
def specification(): return handoff.declaration(legacy(), reference(), physical())


class AccountedComputeBoundary(unittest.TestCase):
    def launch(self):
        return dict(kind='axone_P6_frozen_matrix_recovery_launch', controller_source_commit=compute.RECOVERY_PRODUCER,
            control_root_commit='5a7068e2e8954cc627474e32cb85e2cb02e809a8',
            output=str(DATA/'Experiments/local-p6-group-matrix-41f4f1c4-execution-02'), process_id=7, process_creation_utc='fixture')

    def state(self): return dict(controller_source_commit=compute.RECOVERY_PRODUCER, finished=True, complete=True, evaluation_matrix_complete=True)

    def test_01_schema5_preserves_local_predecessor_and_partial_counts(self):
        old = legacy(); before = copy.deepcopy(old)
        value = handoff.declaration(old, reference(), physical())
        self.assertEqual(value['P6'], old['P6']); self.assertEqual(old, before)
        self.assertIsNone(compute.contract(value)); self.assertEqual(value['schema_version'], 5)
        self.assertIs(value['accounted_parent_catalog']['p6_full_numeric_completion'], False)

    def test_02_ambiguous_promoted_boolean_or_foreign_publication_is_refused(self):
        for mode in ('legacy', 'promote', 'boolean', 'foreign'):
            value = specification()
            if mode == 'legacy': value['completed_main_evaluation'] = {}
            elif mode == 'promote': value['accounted_parent_catalog']['p6_full_numeric_completion'] = True
            elif mode == 'boolean': value['schema_version'] = True
            else: value['accounted_publication_record']['path'] = 'E:/wrong.json'
            with self.subTest(mode=mode), self.assertRaises(ValueError): compute.contract(value)

    def test_03_legacy_contracts_remain_separate(self):
        self.assertIsNone(compute.contract(legacy()))
        value = legacy(); value.update(schema_version=4, completed_distributed_main_evaluation=dict(
            kind='axone_distributed_main_completion_reference', schema_version=1,
            complete_original_runtime_attestation=False, original_runtime_uncertainty_preserved=True,
            reader_producer_root='a'*40, pointer=copy.deepcopy(reference()['pointer'])))
        self.assertIsNone(compute.contract(value))
        value['completed_distributed_main_evaluation'] = reference()
        with self.assertRaises(ValueError): compute.contract(value)

    def test_04_incomplete_local_matrix_stops_before_new_catalogue(self):
        state = self.state(); state['complete'] = False
        with patch.object(compute, 'read_control', return_value=(Path('unused'), self.launch(), state)), \
             patch.object(handoff, 'readback') as readback:
            with self.assertRaisesRegex(ValueError, 'P6_full_matrix_not_complete'): compute.ready(DATA, specification(), None)
            readback.assert_not_called()

    def test_05_active_model_stops_before_new_catalogue(self):
        with patch.object(compute, 'read_control', return_value=(Path('unused'), self.launch(), self.state())), \
             patch.object(compute, 'process_inventory', return_value=[dict(pid=8, name='Test_PulseLib_StorageComponents.exe', creation_utc='fixture')]), \
             patch.object(handoff, 'readback') as readback:
            with self.assertRaisesRegex(ValueError, 'active_model_or_build'): compute.ready(DATA, specification(), None)
            readback.assert_not_called()

    def test_06_ready_routes_explicit310_without_legacy_P4_access(self):
        value = dict(parent_count=310, complete_numeric_parent_count=300, partial_numeric_parent_count=10,
                     p6_full_numeric_completion=False)
        with ExitStack() as stack:
            control = stack.enter_context(patch.object(compute, 'read_control', return_value=(Path('unused'), self.launch(), self.state())))
            stack.enter_context(patch.object(compute, 'process_inventory', return_value=[dict(pid=8, name='service.exe', creation_utc='fixture')]))
            stack.enter_context(patch.object(compute, 'recovery_owner', return_value=dict(private=True)))
            stack.enter_context(patch.object(compute.h, 'member', side_effect=lambda root, name: root/name))
            stack.enter_context(patch.object(compute.h, 'verified_pointer', return_value=dict(attempt_relative='fixture', manifest=dict(sha256='3'*64))))
            stack.enter_context(patch.object(compute.h, 'read', return_value=dict(private=True)))
            stack.enter_context(patch.object(compute, 'matrix_valid'))
            stack.enter_context(patch.object(Path, 'exists', return_value=False))
            readback = stack.enter_context(patch.object(handoff, 'readback', return_value=value))
            old = stack.enter_context(patch.object(compute, 'distributed_readback'))
            observation = compute.ready(DATA, specification(), 'seal')
        self.assertEqual(control.call_count, 1); readback.assert_called_once(); old.assert_not_called()
        self.assertEqual(observation['P4_barrier_mode'], handoff.MODE)
        self.assertIs(observation['P4_terminal_readback']['p6_full_numeric_completion'], False)
        self.assertIs(observation['this_snapshot_is_not_a_global_future_launch_lease'], True)

    def test_07_different_published_reference_stops_before_handoff(self):
        with patch.object(handoff.authoring, 'publication_documents', return_value=dict(reference=dict(reference(), reader_producer_root='b'*40))), \
             patch.object(handoff.catalogue, 'handoff') as actual:
            with self.assertRaisesRegex(ValueError, 'same_published_catalogue'): handoff.readback(DATA, specification(), 'seal')
            actual.assert_not_called()

    def test_08_failed_publication_never_becomes_catalogue_admission(self):
        with patch.object(handoff.authoring, 'publication_documents', side_effect=ValueError('actual publisher not closed')), \
             patch.object(handoff.catalogue, 'handoff') as actual:
            with self.assertRaisesRegex(ValueError, 'publisher not closed'): handoff.readback(DATA, specification(), 'seal')
            actual.assert_not_called()

    def test_09_last_boundary_record_mutation_stops_own_future_work(self):
        rows = [dict(path='E:/private/'+str(i)+'.json', bytes=1, sha256='a'*64) for i in range(37)]
        observation = dict(P4_barrier_mode=handoff.MODE, P4_terminal_readback=dict(parent_count=310,
            complete_numeric_parent_count=300, partial_numeric_parent_count=10, p6_full_numeric_completion=False, boundary_records=rows))
        with patch.object(Path, 'is_file', return_value=True), patch.object(handoff.authoring, 'record', return_value=dict(bytes=1, sha256='a'*64)):
            self.assertIsNone(compute.handoff_changed(observation))
        def changed(path): return dict(bytes=2 if str(path).endswith('36.json') else 1, sha256='a'*64)
        with patch.object(Path, 'is_file', return_value=True), patch.object(handoff.authoring, 'record', side_effect=changed):
            self.assertEqual(compute.handoff_changed(observation), 'accounted_P6_boundary_record_changed')

    def test_10_real_route_retains_controls_finalizers_and_catalogue_members(self):
        rec = lambda name: dict(path='E:/private/'+name+'.json', bytes=1, sha256='a'*64)
        documents = dict(reference=reference(), records=[rec('publication')])
        actual = dict(global_parent_catalog_admitted=True, parent_count=310, complete_numeric_parent_count=300,
            partial_numeric_parent_count=10, p6_full_numeric_completion=False,
            selected_parent_still_requires_full_archive_verification=True,
            control_records={name: rec(name) for name in ('queue', 'owner')}, finalizer_records=[rec('f'+str(i)) for i in range(24)])
        with patch.object(handoff.authoring, 'publication_documents', return_value=documents), \
             patch.object(handoff.catalogue, 'handoff', return_value=actual) as readback, \
             patch.object(handoff.catalogue, 'archive_pointer', return_value=dict(manifest_relative='manifest', attempt_relative='attempt')), \
             patch.object(handoff.catalogue.legacy, 'member', side_effect=lambda root, name: root/name), \
             patch.object(handoff.authoring, 'record', return_value=dict(bytes=1, sha256='a'*64)), \
             patch('retained_p7_parent.input_adapter', return_value='adapter'):
            value = handoff.readback(DATA, specification(), 'seal')
        readback.assert_called_once_with(DATA, reference(), 'seal', 'adapter')
        self.assertEqual(len(value['boundary_records']), 29)
        self.assertIs(value['p6_full_numeric_completion'], False)

    def test_11_scientific_preflight_accepts_new_completed_mode(self):
        import run_robustness_native_group as group
        with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
            root = Path(temporary)
            args = SimpleNamespace(root_commit='a'*40, control_analysis_pointer=root/'analysis',
                                   control_execution_pointer=root/'execution', runtime=root)
            x = SimpleNamespace(data=root, source=root, seal='seal', rows={})
            boundary = dict(P4_barrier_mode=handoff.MODE)
            stack.enter_context(patch.object(group.compute, 'process_inventory', return_value=[dict(private=True)]))
            idle = stack.enter_context(patch.object(group.compute, 'require_idle'))
            stack.enter_context(patch.object(group.compute, 'handoff_changed', return_value=None))
            stack.enter_context(patch.object(group.admission, 'verify_control', return_value=dict(runtime_inventory='inventory')))
            stack.enter_context(patch.object(group.h, 'read', side_effect=[dict(attempt_relative='fixture'), dict(handoff_before_serial=boundary)]))
            stack.enter_context(patch.object(group.h, 'member', side_effect=lambda base, name: base/name))
            stack.enter_context(patch.object(group.admission.common, 'inventory', return_value='inventory'))
            stack.enter_context(patch.object(group.os, 'cpu_count', return_value=12))
            result = group.preflight(args, x)
        idle.assert_called_once(); self.assertEqual(result, (boundary, 'inventory'))

    def test_12_nonfull_projection_is_not_rebound(self):
        with self.assertRaisesRegex(ValueError, 'full_original_projection'):
            handoff.rebind_metadata({}, lambda name: b'{}\n', specification())


class AccountedMetadataDerivative(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from test_bound_p7_authoring import BoundP7Authoring as fixture
        fixture.setUpClass()
        cls.reference = fixture.reference
        cls.specification = handoff.declaration(legacy(), cls.reference, physical())
        cls.code = Path(os.environ['AXONE_AUTHORING_CODE_ROOT'])
        def old_bytes(name):
            path = SOURCE/name
            return path.read_bytes() if path.is_file() else (cls.code/Path(name).name).read_bytes()
        def new_bytes(name):
            path = cls.code/Path(name).name
            return path.read_bytes() if path.is_file() and name.startswith(bindings.h.SCRIPTS) else old_bytes(name)
        cls.old_bytes, cls.new_bytes = staticmethod(old_bytes), staticmethod(new_bytes)
        bound = bindings.declaration_files(fixture.actual, bindings.source_inputs(SOURCE), accounted_reference=cls.reference)
        policy = dict(registry_directory=r'C:\Projects\nmsdk-axone-control\private-derivative-capacity',
                      capability_record=dict(bytes=3, sha256='0'*64))
        external = [dict(name='archive_marker', path=bindings.DATA+r'\archive.root.json', bytes=3, sha256='1'*64),
                    dict(name='P7_capacity_policy', path=policy['registry_directory']+r'\capability.json', bytes=3, sha256='0'*64)]
        cls.original = runtime.projection_files(bound, old_bytes,
            [native.canonical_record(name, old_bytes(name)) for name in native.OWN], '0'*40, '1'*40, policy, external)
        cls.before = {name: bindings.h.sha(raw) for name, raw in cls.original.items()}
        cls.derived, cls.extra, cls.summary = handoff.rebind_metadata(cls.original, new_bytes, cls.specification)

    def test_13_all_scientific_conditions_and_parents_are_byte_identical(self):
        self.assertEqual(self.before, {name: bindings.h.sha(raw) for name, raw in self.original.items()})
        self.assertEqual(len(self.derived), 35601)
        for section, count in (('conditions/', 16740), ('bound-conditions/', 16740), ('parents/', 310)):
            names = [name for name in self.original if name.startswith(bindings.OUTPUT+section)]
            self.assertEqual(len(names), count)
            self.assertTrue(all(self.original[name] == self.derived[name] for name in names))
        self.assertIs(self.summary['p6_full_numeric_completion'], False)

    def test_14_all66_recipes_bind_new_schema_and_code_bytes(self):
        expected = native.canonical_record(handoff.PRED, self.extra[handoff.PRED])
        for number in range(66):
            name = runtime.PROTOCOLS+f'shard{number:03d}.json'
            recipe = json.loads(self.derived[name]); native.declared_tests(recipe)
            refs = {row['workspace_path']: row for row in recipe['source_records']}
            self.assertEqual(refs[handoff.PRED], expected)
            for short in ('accounted_compute_handoff.py', 'robustness_compute_guard.py', 'run_robustness_native_group.py'):
                path = bindings.h.SCRIPTS+short
                self.assertEqual(refs[path], native.canonical_record(path, self.new_bytes(path)))

    def test_15_group_and_control_references_are_rebuilt_without_selection_change(self):
        index = json.loads(self.derived[bindings.BASE+'window-group-plan-v1/index.json'])
        self.assertEqual(index['group_count'], 1674)
        for ref in index['groups']:
            self.assertEqual(bindings.record(ref['workspace_path'], self.derived[ref['workspace_path']]), ref)
            group = json.loads(self.derived[ref['workspace_path']])
            for task in group['tasks']:
                recipe = task['protocol_record']
                self.assertEqual(bindings.record(recipe['workspace_path'], self.derived[recipe['workspace_path']]), recipe)
        path = bindings.BASE+'window-control-v1/plan.json'
        old, new = json.loads(self.original[path]), json.loads(self.derived[path])
        for key in ('controlled_condition_id', 'condition_record', 'case_ids', 'samples_per_case', 'windows_per_case'):
            self.assertEqual(old[key], new[key])
        self.assertEqual(self.summary['changed_technical_files'], 1743)

    def test_16_different_global_catalogue_is_rejected(self):
        value = copy.deepcopy(self.specification)
        value['accounted_parent_catalog']['reader_producer_root'] = 'e'*40
        with self.assertRaisesRegex(ValueError, 'same_full310_reference'):
            handoff.rebind_metadata(self.original, self.new_bytes, value)


DATA = Path(bindings.DATA)
if __name__ == '__main__': unittest.main()
