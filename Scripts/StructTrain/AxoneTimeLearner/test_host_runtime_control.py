"""Scope tests: no model may be selected by changing the physical-control contract."""
import copy,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import host_runtime_control as c
def fixture(node='AQUA3060'):
    tag=c.NODES[node];label='host-control-b80d969b-'+tag+'-01'
    def ref(name):return dict(archive_relative=name,bytes=1,sha256='a'*64)
    return dict(kind='axone_host_runtime_serial_control_contract',schema_version=1,execution_node=node,
        compiled_root_commit=c.ROOT,execution_profile=c.PROFILE,expected_test_ids=[c.TEST],
        condition_record=dict(workspace_path=c.CONDITION),plasticity_enabled=False,scientific_matrix_executed=False,
        maximum_parallel_workers=1,execution_limits=copy.deepcopy(c.LIMITS),attempt_id=label,case_id='host_runtime_m4_'+tag,
        producer_root_commit='a'*40,runtime_fingerprint='b'*64,
        producer_records=[dict(workspace_path='Scripts/StructTrain/AxoneTimeLearner/'+name,
            canonical_lf_bytes=1,canonical_lf_sha256='a'*64)for name in c.PRODUCERS],
        primary_claim=ref('Claims/HostRuntimeControl/a.json'),capacity_ticket=ref('Reservations/MainDisk/'+label+'.json'),
        metadata_pointer=ref('Seals/'+c.metadata_label(node)+'/pointer.archive.json'))
class BoundRuntimeControlScope(unittest.TestCase):
    def test_accepts_each_exact_serial_node(self):
        for node in c.NODES:c.validate(fixture(node),node,fixture(node)['runtime_fingerprint'])
    def reject(self,key,value):
        contract=fixture();contract[key]=value
        with self.assertRaises(ValueError):c.validate(contract,'AQUA3060',fixture()['runtime_fingerprint'])
    def test_rejects_old_runtime(self):self.reject('compiled_root_commit','2afbe2145151b9f11f9a93649ec1d3a34cb1ae77')
    def test_rejects_wrong_binary_fingerprint(self):self.reject('runtime_fingerprint','a'*64)
    def test_rejects_other_test(self):self.reject('expected_test_ids',['Other.Train'])
    def test_rejects_plasticity(self):self.reject('plasticity_enabled',True)
    def test_rejects_scientific_matrix(self):self.reject('scientific_matrix_executed',True)
    def test_rejects_parallel_profile(self):self.reject('maximum_parallel_workers',10)
    def test_rejects_changed_wall_budget(self):
        limits=copy.deepcopy(c.LIMITS);limits['maximum_wall_seconds']*=2;self.reject('execution_limits',limits)
    def test_rejects_another_nodes_metadata(self):
        value=fixture('MINIPC')['metadata_pointer'];self.reject('metadata_pointer',value)
    def test_rejects_parent_traversal(self):
        self.reject('primary_claim',dict(archive_relative='Claims/HostRuntimeControl/../x.json',bytes=1,sha256='a'*64))
    def test_rejects_another_node(self):
        with self.assertRaises(ValueError):c.validate(fixture(),'MINIPC',fixture()['runtime_fingerprint'])
    def test_output_budget_boundaries(self):
        self.assertIsNone(c.guard_reason(0,0,65*c.GIB))
        self.assertEqual(c.guard_reason(2*c.GIB,0,65*c.GIB),'primary_threshold')
        self.assertEqual(c.guard_reason(0,8*1024**2,65*c.GIB),'log_threshold')
        self.assertEqual(c.guard_reason(0,0,63*c.GIB),'free_disk_threshold')
if __name__=='__main__':unittest.main()
