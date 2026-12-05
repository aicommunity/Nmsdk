"""Pure dispatch-scope fixtures; no model or Native evidence is manufactured."""
import copy,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import retained_main_runtime_contract as c
def fixture():
    condition=dict(kind='axone_retained_main_p6_continuation_condition',id='fixture',original_native_execution_verified=False,
        training_repeated=False,calibration_repeated=False,complete_old_windows_repeated=False,
        original_native_pointer=dict(manifest_sha256='a'*64),post_cal_archive=dict(raw_sha256='b'*64),windows=[dict(id='test212')])
    key,identity=c.identity(condition);source_record=dict(workspace_path='fixture.json');original=dict(execution_limits=dict(maximum_wall_seconds=19580,maximum_memory_bytes=1024**3))
    value=dict(kind='axone_retained_main_native_contract',schema_version=1,execution_node='AQUA3060',compiled_root_commit=c.ROOT,runtime_profile='retained_main',
        protocol_id=c.PROFILE,case_id='fixture',condition_record=source_record,expected_test_ids=[c.PREFIX+'fixture'],attempt_id='retained-main-63e99adf-000-01',
        execution_limits=copy.deepcopy(original['execution_limits']),maximum_new_presentations=1,maximum_parallel_native_workers=10,
        primary_identity=identity,primary_key=key,producer_root_commit='a'*40,runtime_fingerprint='c'*64,
        producer_records=[dict(workspace_path='Scripts/StructTrain/AxoneTimeLearner/'+n,canonical_lf_bytes=1,canonical_lf_sha256='d'*64)for n in c.PRODUCERS],
        primary_claim=dict(archive_relative='Claims/RetainedMainWindow/'+key+'.json'),capacity_ticket=dict(archive_relative='Reservations/MainDisk/retained-main-63e99adf-000-01.json'))
    return condition,original,source_record,value
class ContractScope(unittest.TestCase):
    def setUp(self):self.condition,self.original,self.record,self.value=fixture()
    def check(self):c.validate(self.value,self.condition,self.original,self.record,0,'AQUA3060')
    def test_scoped_fixture(self):self.check()
    def reject(self,key,value):
        self.value[key]=value
        with self.assertRaises(ValueError):self.check()
    def test_wrong_root(self):self.reject('compiled_root_commit','0'*40)
    def test_wrong_node(self):self.reject('execution_node','MINIPC')
    def test_wrong_case(self):self.reject('case_id','other')
    def test_wrong_test(self):self.reject('expected_test_ids',['Other.Train'])
    def test_changed_wall_limit(self):self.reject('execution_limits',dict(self.original['execution_limits'],maximum_wall_seconds=86400))
    def test_wrong_attempt(self):self.reject('attempt_id','retained-main-63e99adf-001-01')
    def test_wrong_claim(self):self.reject('primary_key','0'*64)
    def test_missing_producer(self):self.value['producer_records'].pop();self.assertRaises(ValueError,self.check)
    def test_metadata_change_never_releases_same_primary(self):
        before=c.identity(self.condition);self.condition['comment']='new source-only metadata';self.assertEqual(c.identity(self.condition),before)
    def test_promoted_old_native_is_not_a_new_primary(self):
        self.condition['original_native_execution_verified']=True
        with self.assertRaises(ValueError):c.identity(self.condition)
if __name__=='__main__':unittest.main()
