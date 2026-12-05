"""Controller boundaries and actual temporary files; no scientific Native run."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_robustness_native_group as p


class NativeGroup(unittest.TestCase):
    def setUp(self):
        self.root='a'*40
        self.group=dict(kind='axone_robustness_native_group_declaration',schema_version=1,runtime_execution_allowed=False,
            id='group0000',ordinal=0,resource_profile=p.plan.PROFILE,tasks=[{'case_id':'case'+str(i)} for i in range(10)])
        self.ids=p.names(self.root,self.group)
        self.native={'manifest':{'sha256':'b'*64}}
        self.stage={'manifest':{'sha256':'c'*64}}
        self.proof=dict(kind='axone_robustness_batch_analysis',analysis_complete=True,native_execution_verified=True,
            case_id='case0',source_commit=self.root,native_manifest_sha256='b'*64,models_executed=False,
            training_performed=False,calibration_performed=False,archived_group_evidence=dict(
                group_manifest_sha256='c'*64,case_id='case0',runtime_execution_authorized=False))

    def test_01_names_preserve_exactly_ten_conditions(self):
        self.assertEqual(list(self.ids['cases']),[row['case_id'] for row in self.group['tasks']])
        self.assertEqual(len(set(self.ids['cases'].values())),10)
    def test_02_other_group_cannot_share_output_namespace(self):
        other=p.names(self.root,dict(self.group,id='group0001',ordinal=1))
        self.assertTrue(set(other['cases'].values()).isdisjoint(self.ids['cases'].values()))
    def test_03_invalid_root_cannot_select_output(self):
        with self.assertRaises(ValueError):p.names('a'*39,self.group)
    def test_04_duplicate_group_member_is_refused(self):
        value=deepcopy(self.group);value['tasks'][-1]=value['tasks'][0]
        with self.assertRaises(ValueError):p.names(self.root,value)
    def test_05_partial_group_is_refused(self):
        with self.assertRaises(ValueError):p.names(self.root,dict(self.group,tasks=self.group['tasks'][:-1]))
    def test_06_all_twenty_four_quotas_have_unique_ids(self):
        rows=p.allocations(self.ids,self.group['tasks'],self.root,1024)
        self.assertEqual(len(rows),24);self.assertEqual(len({r['attempt_id'] for r in rows}),24)
    def test_07_ten_native_quotas_keep_nine_GiB_each(self):
        rows=p.allocations(self.ids,self.group['tasks'],self.root,1024)
        self.assertEqual([r['amount'] for r in rows if r['purpose']=='native'],[9*p.GIB]*10)
    def test_08_readers_stage_registry_and_runtime_have_separate_accounting(self):
        rows=p.allocations(self.ids,self.group['tasks'],self.root,1024)
        self.assertEqual(len([r for r in rows if r['purpose']=='analysis']),14)
        self.assertEqual(sum(r['amount'] for r in rows if r['case_id']=='p7_runtimes'),10240)
    def test_09_runtime_copy_limit_is_not_silently_exceeded(self):
        for value in (0,True,2*p.GIB):
            with self.assertRaises(ValueError):p.allocations(self.ids,self.group['tasks'],self.root,value)
    def test_10_reservations_have_distinct_owner_nonces(self):
        rows=p.allocations(self.ids,self.group['tasks'],self.root,1)
        self.assertEqual(len({r['owner_nonce'] for r in rows}),24)
    def test_11_metadata_stop_precedes_any_handoff_read(self):
        with patch.object(p,'tree_bytes',return_value=2*p.META),patch.object(p.compute,'handoff_changed',side_effect=AssertionError('unexpected read')):
            self.assertEqual(p.stop_reason(Path('unused'),Path('unused'),{}),'pipeline_metadata_stop_threshold')
    def test_12_free_disk_floor_stops_group(self):
        with patch.object(p,'tree_bytes',return_value=0),patch.object(p.shutil,'disk_usage',return_value=SimpleNamespace(free=1)):
            self.assertEqual(p.stop_reason(Path('unused'),Path('unused'),{}),'minimum_free_disk')
    def test_13_closed_boundary_change_is_not_ignored(self):
        with (patch.object(p,'tree_bytes',return_value=0),patch.object(p.shutil,'disk_usage',return_value=SimpleNamespace(free=64*p.GIB)),
              patch.object(p.compute,'handoff_changed',return_value='P4_closed_control_changed')):
            self.assertEqual(p.stop_reason(Path('unused'),Path('unused'),{}),'P4_closed_control_changed')
    def test_14_monitor_cancels_only_its_supplied_job(self):
        class Job:
            def cancel(self):return {'closed':True}
            def poll(self):raise AssertionError('unsafe work polled')
        with patch.object(p,'stop_reason',return_value='stop'):
            self.assertEqual(p.monitor(Job(),None,None,None),({'closed':True},'stop'))
    def test_15_conflicting_slot_and_coordinator_roles_are_refused(self):
        with patch.object(sys,'argv',['runner','--slot-request','fake','--worker-request','fake','--native-group-ticket','fake']):
            with self.assertRaisesRegex(ValueError,'one_owned_slot_role'):p.main()
    def test_16_coordinator_cannot_borrow_a_native_slot_ticket(self):
        with patch.object(sys,'argv',['runner','--worker-request','fake','--native-group-ticket','fake']):
            with self.assertRaisesRegex(ValueError,'coordinator_has_no_native_slot'):p.main()
    def test_17_missing_main_arguments_stop_before_shared_lock(self):
        with patch.object(sys,'argv',['runner']),patch.object(p,'exclusive_dispatch',side_effect=AssertionError('unexpected lock')):
            with self.assertRaisesRegex(ValueError,'complete_group_arguments'):p.main()
    def test_18_changed_slot_request_stops_before_claims(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'slot.json';path.write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError,'immutable_slot_request'):p.slot(SimpleNamespace(slot_request=path,slot_request_sha256='0'*64))
    def test_19_changed_coordinator_request_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'worker.json';path.write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError,'immutable_coordinator_request'):p.worker(SimpleNamespace(worker_request=path,worker_request_sha256='0'*64))
    def test_20_other_slot_request_kind_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'slot.json';path.write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError,'slot_request_kind'):p.slot(SimpleNamespace(slot_request=path,slot_request_sha256=p.record(path)['sha256']))
    def test_21_other_coordinator_request_kind_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'worker.json';path.write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError,'coordinator_request_kind'):p.worker(SimpleNamespace(worker_request=path,worker_request_sha256=p.record(path)['sha256']))
    def test_22_registry_copy_retains_actual_bytes_and_original_names(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);registry=root/'registry';registry.mkdir();(registry/'file.json').write_bytes(b'{"closed":true}')
            stage=root/'stage';stage.mkdir();p.retained_registry(registry,stage)
            value=json.loads((stage/'group-capture.json').read_bytes())
            self.assertEqual(value['files'][0]['source_path'],str(registry/'file.json'))
            self.assertEqual((stage/value['files'][0]['retained_relative']).read_bytes(),b'{"closed":true}')
    def test_23_existing_capture_directory_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);registry=root/'registry';registry.mkdir();stage=root/'stage';stage.mkdir();(stage/'retained-group-registry').mkdir()
            with self.assertRaises(FileExistsError):p.retained_registry(registry,stage)
    def test_24_independent_reader_can_keep_a_negative_classifier(self):
        self.proof['waveform']={'TP':0,'FN':1};self.proof['classifier_accepted_before_test']=False
        p.reader_result(self.proof,'case0',self.root,self.native,self.stage)
    def test_25_reader_from_another_native_cannot_be_substituted(self):
        with self.assertRaises(ValueError):p.reader_result(dict(self.proof,native_manifest_sha256='d'*64),'case0',self.root,self.native,self.stage)
    def test_26_reader_must_reference_this_closed_native_stage(self):
        value=deepcopy(self.proof);value['archived_group_evidence']['group_manifest_sha256']='d'*64
        with self.assertRaises(ValueError):p.reader_result(value,'case0',self.root,self.native,self.stage)
    def test_27_archive_reader_must_not_grant_new_runtime(self):
        value=deepcopy(self.proof);value['archived_group_evidence']['runtime_execution_authorized']=True
        with self.assertRaises(ValueError):p.reader_result(value,'case0',self.root,self.native,self.stage)
    def test_28_group_closure_is_not_a_closed_analysis_worker_receipt(self):
        with self.assertRaisesRegex(ValueError,'owned_worker_closure_required'):
            p.settle_stage(None,None,None,{},dict(kind='axone_windows_group_run_result',all_owned_worker_jobs_closed=True))
    def test_29_actual_busy_inventory_stops_preflight_before_control_or_claims(self):
        with (patch.object(p.compute,'process_inventory',return_value=[{'pid':7,'name':'Test_PulseLib_StorageComponents.exe'}]),
              patch.object(p.admission,'verify_control',side_effect=AssertionError('unexpected control')),
              patch.object(p.claims,'acquire',side_effect=AssertionError('unexpected claim'))):
            with self.assertRaisesRegex(ValueError,'active_model_or_build'):p.preflight(None,None)
    def test_30_resume_flag_cannot_request_automatic_native_replay(self):
        with patch.object(sys,'argv',['runner','--resume']):
            with self.assertRaises(SystemExit):p.main()


if __name__ == '__main__':unittest.main()
