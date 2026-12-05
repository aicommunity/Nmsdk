"""Pure P7 admission fixtures; no model, Native evidence or launch lease."""
import copy,json,os,sys,unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import distributed_main_completion as c
import robustness_compute_guard as p
import main_capacity

SOURCE=Path(os.environ['AXONE_READER_SOURCE_ROOT'])
POLICY='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/engineering-pipeline-source-v1/compute-predecessor.json'
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')

def reference():
    return dict(kind='axone_distributed_main_completion_reference',schema_version=1,
        complete_original_runtime_attestation=False,original_runtime_uncertainty_preserved=True,reader_producer_root='1'*40,
        pointer=dict(archive_relative='Seals/source-fixture-only/pointer.archive.json',bytes=500,sha256='2'*64,manifest_sha256='3'*64))

def policy():
    value=json.loads((SOURCE/POLICY).read_bytes());value.update(schema_version=4,completed_distributed_main_evaluation=reference());return value

class DistributedHandoff(unittest.TestCase):
    def test_01_reference_validates_only_shape(self):self.assertIsNone(c.reference_contract(reference()))
    def test_02_original_attestation_cannot_be_promoted_or_omitted(self):
        for field in ('complete_original_runtime_attestation','original_runtime_uncertainty_preserved'):
            value=reference();value[field]=not value[field]
            with self.assertRaises(ValueError):c.reference_contract(value)
            value=reference();value.pop(field)
            with self.assertRaises(ValueError):c.reference_contract(value)
    def test_03_pointer_requires_exact_relative_seal_and_hashes(self):
        for change in (dict(archive_relative='Seals/../wrong/pointer.archive.json'),dict(archive_relative='C:/foreign/pointer.archive.json'),
                       dict(archive_relative='Seals//pointer.archive.json'),dict(sha256='bad'),dict(manifest_sha256='bad'),dict(extra=True)):
            value=reference();value['pointer'].update(change)
            with self.assertRaises(ValueError):c.reference_contract(value)
    def test_04_boolean_versions_sizes_and_nonpublished_roots_are_refused(self):
        for change in (dict(schema_version=True),dict(reader_producer_root='not-published')):
            value=reference();value.update(change)
            with self.assertRaises(ValueError):c.reference_contract(value)
        for size in (True,0,1024**2+1):
            value=reference();value['pointer']['bytes']=size
            with self.assertRaises(ValueError):c.reference_contract(value)
    def test_05_schema4_keeps_all_recovered_local_predecessor_requirements(self):
        self.assertIsNone(p.contract(policy()))
        for field,new in [('shared_preparation_lock_required',False),('runtime_execution_allowed',True)]:
            value=policy();value[field]=new
            with self.assertRaises(ValueError):p.contract(value)
        value=policy();value['P6']['root_commit']='0'*40
        with self.assertRaises(ValueError):p.contract(value)
    def test_06_schema3_is_preserved_and_two_main_families_are_ambiguous(self):
        value=policy();value['completed_main_evaluation']={}
        with self.assertRaisesRegex(ValueError,'ambiguous_main_handoff'):p.contract(value)
        value=json.loads((SOURCE/POLICY).read_bytes());value.update(schema_version=3,completed_main_evaluation=dict(
            root_commit='1'*40,producer_root='2'*40,pointer_relative='Seals/legacy/pointer.archive.json',pointer_record=dict(bytes=10,sha256='3'*64)))
        self.assertIsNone(p.contract(value))
    def launch(self):
        return dict(kind='axone_P6_frozen_matrix_recovery_launch',controller_source_commit=p.RECOVERY_PRODUCER,
            control_root_commit='5a7068e2e8954cc627474e32cb85e2cb02e809a8',
            output=str(DATA/'Experiments/local-p6-group-matrix-41f4f1c4-execution-02'),process_id=7,process_creation_utc='fixture')
    def state(self):return dict(controller_source_commit=p.RECOVERY_PRODUCER,finished=True,complete=True,evaluation_matrix_complete=True)
    def test_07_incomplete_local_matrix_stops_before_distributed_readback(self):
        state=self.state();state['complete']=False
        with patch.object(p,'read_control',return_value=(Path('unused'),self.launch(),state)),patch.object(p,'distributed_readback')as readback:
            with self.assertRaisesRegex(ValueError,'P6_full_matrix_not_complete'):p.ready(DATA,policy(),None)
            readback.assert_not_called()
    def test_08_active_model_stops_before_distributed_readback(self):
        rows=[dict(pid=8,name='Test_PulseLib_StorageComponents.exe',creation_utc='fixture')]
        with patch.object(p,'read_control',return_value=(Path('unused'),self.launch(),self.state())),patch.object(p,'process_inventory',return_value=rows),patch.object(p,'distributed_readback')as readback:
            with self.assertRaisesRegex(ValueError,'active_model_or_build'):p.ready(DATA,policy(),None)
            readback.assert_not_called()
    def test_09_ready_preserves_typed_unknown_without_visiting_legacy_P4(self):
        result=dict(complete_original_runtime_attestation=False,selected_parent_still_requires_full_archive_verification=True)
        with ExitStack()as stack:
            control=stack.enter_context(patch.object(p,'read_control',return_value=(Path('unused'),self.launch(),self.state())))
            stack.enter_context(patch.object(p,'process_inventory',return_value=[dict(pid=8,name='service.exe',creation_utc='fixture')]))
            stack.enter_context(patch.object(p,'recovery_owner',return_value={'source_fixture_only':True}))
            stack.enter_context(patch.object(p.h,'member',side_effect=lambda root,name:root/name))
            stack.enter_context(patch.object(p.h,'verified_pointer',return_value=dict(attempt_relative='fixture',manifest=dict(sha256='3'*64))))
            stack.enter_context(patch.object(p.h,'read',return_value={'source_fixture_only':True}))
            stack.enter_context(patch.object(p,'matrix_valid'))
            stack.enter_context(patch.object(Path,'exists',return_value=False))
            readback=stack.enter_context(patch.object(p,'distributed_readback',return_value=result))
            observation=p.ready(DATA,policy(),object())
            self.assertEqual(observation['P4_barrier_mode'],'completed_distributed_main_evaluation_read_back')
            self.assertIs(observation['P4_terminal_readback']['complete_original_runtime_attestation'],False)
            self.assertIs(observation['this_snapshot_is_not_a_global_future_launch_lease'],True)
            self.assertEqual(control.call_count,1);readback.assert_called_once()
    def test_10_changed_catalog_or_control_stops_only_our_future_work(self):
        row=dict(path=str(DATA/'Seals/source-fixture-only/pointer.archive.json'),bytes=20,sha256='4'*64)
        observation=dict(P4_barrier_mode='completed_distributed_main_evaluation_read_back',P4_terminal_readback=dict(matrix_pointer=row,control_records=[dict(row,path=str(p.CONTROL/'fixture.json'))]))
        with patch.object(Path,'is_file',return_value=True),patch.object(main_capacity,'record',return_value=dict(bytes=20,sha256='4'*64)):
            self.assertIsNone(p.handoff_changed(observation))
        with patch.object(Path,'is_file',return_value=True),patch.object(main_capacity,'record',return_value=dict(bytes=21,sha256='4'*64)):
            self.assertEqual(p.handoff_changed(observation),'completed_P6_or_P4_record_changed')
    def test_11_foreign_input_adapter_is_rejected_before_handoff(self):
        with patch.object(Path,'read_bytes',return_value=b'changed'),patch.object(p.subprocess,'check_output',return_value=b'published'),patch.object(c,'handoff')as readback:
            with self.assertRaisesRegex(ValueError,'distributed_input_adapter_not_published'):p.distributed_readback(DATA,reference(),object())
            readback.assert_not_called()

if __name__=='__main__':unittest.main()
