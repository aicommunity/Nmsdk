"""Server-only refusal tests; fixtures never create a live execution admission."""
from copy import deepcopy
import socket
import sys
from pathlib import Path
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parent))
import node_serial_control as c


def example(node='MINIPC'):
    tag=c.NODES[node];attempt='node-control-2afbe214-'+tag+'-01'
    def ref(name):return dict(archive_relative=name,bytes=1,sha256='0'*64)
    return dict(kind='axone_windows_node_serial_control_contract',schema_version=1,execution_node=node,
        compiled_root_commit=c.ROOT,execution_profile=c.PROFILE,expected_test_ids=[c.TEST],models_executed_by_tests=True,
        scientific_matrix_executed=False,maximum_parallel_workers=1,execution_limits=deepcopy(c.LIMITS),attempt_id=attempt,
        case_id='node_serial_m4_'+tag,baseline_manifest_sha256='688a2471bab154982bf51297639f981c43f3dae915ae1b9d386ed1baec444eb9',
        producer_root_commit='0'*40,producer_records=[dict(workspace_path='Scripts/StructTrain/AxoneTimeLearner/'+name,
            canonical_lf_bytes=1,canonical_lf_sha256='0'*64)for name in
            ('Run-AxoneNodeSerialControl.py','node_serial_control.py','Run-AxoneMetadataWorker.py','node_archive_drive.py')],
        condition_record=dict(workspace_path='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/local-m4-v1/aligned_teacher_frozen.json'),
        primary_claim=ref('Claims/NodeSerialControl/'+'0'*64+'.json'),capacity_ticket=ref('Reservations/MainDisk/'+attempt+'.json'),
        metadata_pointer=ref('Seals/main-evaluation-admission-full-2afbe214-'+tag+'-03/pointer.archive.json'))


class NodeSerialControl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')

    def test_exact_two_node_profiles(self):
        for node in c.NODES:c.validate(example(node),node)

    def test_rejects_another_or_swapped_node(self):
        for node in ('AQUA3060','RYZEN7-5825U','OTHER'):
            with self.subTest(node=node),self.assertRaises(ValueError):c.validate(example(),node)

    def test_rejects_model_and_profile_mutations(self):
        for key,value in dict(compiled_root_commit='a'*40,execution_profile='other',expected_test_ids=['Other.Test'],
            models_executed_by_tests=False,scientific_matrix_executed=True,maximum_parallel_workers=10,
            attempt_id='node-control-2afbe214-n08-02',case_id='matrix_case',baseline_manifest_sha256='a'*64).items():
            with self.subTest(key=key),self.assertRaises(ValueError):
                value_contract=example();value_contract[key]=value;c.validate(value_contract,'MINIPC')

    def test_rejects_changed_limits(self):
        for key in c.LIMITS:
            value=example();value['execution_limits'][key]+=1
            with self.subTest(key=key),self.assertRaises(ValueError):c.validate(value,'MINIPC')

    def test_rejects_missing_producer_and_condition(self):
        for key in ('producer_records','condition_record','producer_root_commit'):
            value=example();value.pop(key)
            with self.subTest(key=key),self.assertRaises(ValueError):c.validate(value,'MINIPC')

    def test_rejects_short_commit_or_incomplete_inventory(self):
        value=example();value['producer_root_commit']='0'*8
        with self.assertRaises(ValueError):c.validate(value,'MINIPC')
        value=example();value['producer_records'].pop()
        with self.assertRaises(ValueError):c.validate(value,'MINIPC')

    def test_rejects_reference_escape(self):
        for relative in ('../escape.json','C:/elsewhere','/root.json','Claims/../x','Claims/NodeSerialControl/../../x'):
            value=example();value['primary_claim']['archive_relative']=relative
            with self.subTest(relative=relative),self.assertRaises(ValueError):c.validate(value,'MINIPC')

    def test_rejects_ticket_and_admission_from_another_node(self):
        for key in ('capacity_ticket','metadata_pointer'):
            value=example();value[key]=example('RYZEN7-5825U')[key]
            with self.subTest(key=key),self.assertRaises(ValueError):c.validate(value,'MINIPC')

    def test_primary_output_guard(self):
        self.assertEqual(c.guard_reason(c.LIMITS['maximum_primary_bytes']-32*1024**2,0,100*c.GIB),'node_control_primary_threshold')

    def test_log_guard(self):
        self.assertEqual(c.guard_reason(0,7*1024**2,100*c.GIB),'node_control_log_threshold')

    def test_disk_guard_and_room(self):
        self.assertEqual(c.guard_reason(0,0,64*c.GIB-1),'node_control_free_disk_threshold')
        self.assertIsNone(c.guard_reason(32*1024**2,1,64*c.GIB))

    def test_only_exact_precalculation_recovery_is_admitted(self):
        value=example();value.update(contract_revision=2,attempt_id='node-control-2afbe214-n08-02')
        value['capacity_ticket']['archive_relative']='Reservations/MainDisk/'+value['attempt_id']+'.json'
        value['precalculation_recovery']=dict(original_attempt_id='node-control-2afbe214-n08-01',model_calculate_called=False,
            original_primary_producer_root_commit='bd09f593b3f9b177fe7315581e4816224a3c9d58',
            negative_pointer=dict(archive_relative='Seals/node-control-2afbe214-n08-01/pointer.archive.json',bytes=1,sha256='0'*64),
            admission=dict(archive_relative='Claims/NodeSerialControl/'+'0'*64+'.recovery-02.json',bytes=1,sha256='0'*64))
        c.validate(value,'MINIPC');value['precalculation_recovery']['model_calculate_called']=True
        with self.assertRaises(ValueError):c.validate(value,'MINIPC')
        value['precalculation_recovery']['model_calculate_called']=False;value['attempt_id']='node-control-2afbe214-n08-03'
        with self.assertRaises(ValueError):c.validate(value,'MINIPC')

    def test_disappearing_qsavefile_does_not_cancel_the_control(self):
        temporary=Mock(suffix='.random');temporary.is_file.return_value=True;temporary.stat.side_effect=FileNotFoundError()
        log=Mock(suffix='.log');log.is_file.return_value=True;log.stat.return_value.st_size=64
        trace=Mock(suffix='.zlib');trace.is_file.return_value=True;trace.stat.return_value.st_size=1024
        output=Mock();output.rglob.return_value=[temporary,log,trace]
        self.assertEqual(c.output_bytes(output),(1088,64))

    def test_output_permission_error_is_not_silently_ignored(self):
        path=Mock();path.is_file.return_value=True;path.stat.side_effect=PermissionError()
        output=Mock();output.rglob.return_value=[path]
        with self.assertRaises(PermissionError):c.output_bytes(output)


if __name__=='__main__':unittest.main()
