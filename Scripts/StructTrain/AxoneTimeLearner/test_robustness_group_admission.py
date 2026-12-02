"""Admission components and real file mutations; no synthetic Native admission."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_group_admission as p


class ScientificGroup(unittest.TestCase):
    def setUp(self):
        self.root = 'a'*40
        self.proof = dict(p.aggregate.initial_result(), analysis_complete=True,
            live_quantity_registry_rechecked=True,
            group_execution_accepted_for_P7_control=True, independent_group_audit_complete=True,
            independent_raw_artifact_readback=True, source_commit=self.root, source_scope=p.native.FULL,
            source_model_count=310, source_task_count=16740, actual_native_cases=11, maximum_verified_workers=10)
        tasks = [dict(case_id='case'+str(i)) for i in range(10)]
        self.group = dict(kind='axone_robustness_native_group_declaration', schema_version=1,
            runtime_execution_allowed=False, id='group0000', ordinal=0, resource_profile=p.plan.PROFILE, tasks=tasks)
        self.manifest = {'workers':[{'case_id':row['case_id']} for row in tasks]}
        self.runtime = dict(source_closure={'root':{'head':self.root}}, executable={'sha256':'1'*64},
            app_ini={'sha256':'2'*64}, resolved_libraries=[{'sha256':'3'*64}],
            build_flags={'CMAKE_BUILD_TYPE':'Release'}, compiler={'sha256':'4'*64},
            loaded_process_files=[{'sha256':'5'*64}])
        self.control = dict(source_closure=self.runtime['source_closure'],
            prospective_runtime_sha256=p.digest_json(p.runtime_content_identity(dict(self.runtime, loaded_process_files=None))),
            runtime_content_sha256=p.digest_json(p.runtime_content_identity(self.runtime)))

    def test_01_full_control_flags_are_only_a_shape_component(self):
        self.assertIsNone(p.control_summary(self.proof, self.root))
        self.assertIs(self.proof['scientific_group_execution_accepted'], False)

    def test_02_old_M4_cannot_authorize_P7(self):
        with self.assertRaisesRegex(ValueError, 'full_own_control'):
            p.control_summary(dict(self.proof, kind='axone_native_group_control_analysis'), self.root)

    def test_03_single_parent_engineering_control_cannot_authorize_full_science(self):
        with self.assertRaises(ValueError):
            p.control_summary(dict(self.proof, source_scope=p.native.ENGINEERING, source_model_count=1, source_task_count=54), self.root)

    def test_04_other_compiled_root_is_refused(self):
        with self.assertRaises(ValueError):p.control_summary(self.proof, 'b'*40)

    def test_05_incomplete_or_non_independent_control_is_refused(self):
        for key in ('analysis_complete','independent_group_audit_complete','independent_raw_artifact_readback'):
            with self.assertRaises(ValueError):p.control_summary(dict(self.proof, **{key:False}), self.root)

    def test_06_integer_flags_and_boolean_counts_are_refused(self):
        for key, value in [('analysis_complete',1),('maximum_verified_workers',True),('actual_native_cases',True)]:
            with self.assertRaises(ValueError):p.control_summary(dict(self.proof, **{key:value}), self.root)

    def test_07_missing_native_or_worker_cannot_be_substituted(self):
        for change in ({'actual_native_cases':10}, {'maximum_verified_workers':9}):
            with self.assertRaises(ValueError):p.control_summary(dict(self.proof, **change), self.root)

    def test_08_control_must_not_claim_to_be_a_scientific_replicate(self):
        with self.assertRaises(ValueError):p.control_summary(dict(self.proof, scientific_group_execution_accepted=True), self.root)

    def test_09_full_model_and_task_inventory_is_required(self):
        for change in ({'source_model_count':309}, {'source_task_count':16739}):
            with self.assertRaises(ValueError):p.control_summary(dict(self.proof, **change), self.root)

    def test_10_real_file_record_can_be_checked_without_admission(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'record.json';path.write_bytes(b'{}')
            self.assertEqual(p.checked(p.record(path)), path.resolve())

    def test_11_changed_file_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'record.json';path.write_bytes(b'{}');row=p.record(path);path.write_bytes(b'[]')
            with self.assertRaisesRegex(ValueError, 'file_changed'):p.checked(row)

    def test_12_file_record_cannot_use_boolean_size(self):
        with self.assertRaisesRegex(ValueError, 'file_record'):p.checked({'path':'absent','bytes':True,'sha256':'0'*64})

    def test_13_whole_ten_slot_declaration_is_only_metadata(self):
        self.assertEqual(len(p.declared_group(self.group, self.manifest)['declared_tasks']), 10)

    def test_14_missing_slot_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'exact_declared_ten'):p.declared_group(self.group, {'workers':self.manifest['workers'][:-1]})

    def test_15_wrong_slot_order_is_refused(self):
        with self.assertRaises(ValueError):p.declared_group(self.group, {'workers':list(reversed(self.manifest['workers']))})

    def test_16_slot_from_another_group_is_refused(self):
        value=deepcopy(self.manifest);value['workers'][-1]['case_id']='another'
        with self.assertRaises(ValueError):p.declared_group(self.group, value)

    def test_17_captured_control_identity_accepts_its_same_bytes(self):p.runtime_valid(self.runtime, self.control)

    def test_18_before_launch_does_not_invent_observed_DLLs(self):
        p.runtime_valid(dict(self.runtime, loaded_process_files=None), self.control)

    def test_19_changed_executable_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'compiled_runtime_identity'):
            p.runtime_valid(dict(self.runtime, executable={'sha256':'f'*64}), self.control)

    def test_20_changed_compiler_or_build_profile_is_refused(self):
        for change in ({'compiler':{'sha256':'f'*64}}, {'build_flags':{'CMAKE_BUILD_TYPE':'Debug'}}):
            with self.assertRaises(ValueError):p.runtime_valid(dict(self.runtime, **change), self.control)

    def test_21_changed_loaded_DLL_is_refused_after_capture(self):
        with self.assertRaisesRegex(ValueError, 'captured_runtime_identity'):
            p.runtime_valid(dict(self.runtime, loaded_process_files=[{'sha256':'f'*64}]), self.control)

    def test_22_other_source_closure_is_refused(self):
        with self.assertRaises(ValueError):p.runtime_valid(dict(self.runtime, source_closure={'root':{'head':'b'*40}}), self.control)

    def test_23_old_qualification_ticket_cannot_route_full_P7(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'ticket.json';path.write_text(json.dumps({'kind':'axone_native_group_slot_ticket',
                'schema_version':1,'execution_scope':'native_qualification_only'}))
            with self.assertRaisesRegex(ValueError, 'scientific_group_verifier_route'):
                p.native.execution_scope({'scope':p.native.FULL}, path)

    def test_24_route_selection_does_not_admit_a_synthetic_kernel_job(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'ticket.json';path.write_text(json.dumps({'kind':'axone_native_group_slot_ticket',
                'schema_version':2,'execution_scope':p.SCOPE,'scientific_binding':{}}))
            self.assertIsNone(p.native.execution_scope({'scope':p.native.FULL}, path))
            with self.assertRaisesRegex(RuntimeError, 'native_group_ticket_schema_or_scope'):
                p.common._admit(path,source_root=temporary,source_root_commit=self.root,data_root=temporary,
                    archive_id=p.h.ARCHIVE,runtime=temporary,protocol=path,selected_test_id='fake',output=temporary,
                    memory_bytes=1024**3,wall_seconds=86400,scope=p.SCOPE,schema_version=2,binding_validator=lambda *a:None)

    def test_25_pure_readback_propagates_missing_real_archive_without_outputs(self):
        seal=type('Seal',(),{'root_identity':staticmethod(lambda data,archive:(data,None,None))})()
        with patch.object(p.h,'verified_pointer',side_effect=FileNotFoundError('missing real control')):
            with self.assertRaises(FileNotFoundError):p.aggregate.readback(Path('absent'), Path('absent'), seal)

    def test_26_missing_binding_does_not_acquire_or_release_primary_claims(self):
        with tempfile.TemporaryDirectory() as temporary:
            with patch.object(p.claims,'acquire',side_effect=AssertionError('unexpected acquire')):
                with self.assertRaises(FileNotFoundError):p.binding_valid(Path(temporary)/'absent.json', {}, None)


if __name__ == '__main__':unittest.main()
