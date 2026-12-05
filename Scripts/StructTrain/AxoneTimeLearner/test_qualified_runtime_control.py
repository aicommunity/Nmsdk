"""Control contracts and negative admission documents; no model is started."""
import copy,hashlib,importlib.util,json,sys,tempfile,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualified_runtime_control as c
import qualified_axone_runtime as q
spec=importlib.util.spec_from_file_location('qualified_scope_seal',Path(__file__).with_name('Seal-Server15Attempt.py'))
seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)

def fixture(profile='main_peers',node='AQUA3060',role='serial'):
    root=q.PROFILES[profile]['root'];attempt=c.label(profile,node,role)
    def ref(name):return dict(archive_relative=name,bytes=1,sha256='a'*64)
    return dict(kind='axone_qualified_runtime_control_contract',schema_version=1,runtime_profile=profile,
        compiled_root_commit=root,execution_node=node,control_role=role,attempt_id=attempt,case_id=role,execution_limits=copy.deepcopy(c.LIMITS),
        expected_test_ids=[c.TEST],plasticity_enabled=False,scientific_matrix_executed=False,producer_root_commit='b'*40,
        producer_records=[dict(workspace_path=c.SCRIPTS+n,canonical_lf_bytes=1,canonical_lf_sha256='c'*64)for n in c.PRODUCERS],
        runtime_fingerprint='d'*64,primary_identity=c.identity(profile,node,role,'d'*64),
        condition_record=dict(workspace_path=c.CONDITION,canonical_lf_bytes=1,canonical_lf_sha256='e'*64),
        primary_claim=ref('Claims/QualifiedRuntimeControl/fixture.json'),capacity_ticket=ref('Reservations/MainDisk/'+attempt+'.json'),
        metadata_pointer=ref('Seals/'+q.metadata_label(profile,node)+'/pointer.archive.json'))

class ContractScope(unittest.TestCase):
    def test_all_four_runtime_node_pairs_have_exact_eleven_distinct_controls(self):
        attempts=set()
        for profile in q.PROFILES:
            for node in q.PROFILES[profile]['metadata']:
                for role in ['serial']+['p'+str(i).zfill(2)for i in range(10)]:
                    v=fixture(profile,node,role);c.validate(v,node);self.assertNotIn(v['attempt_id'],attempts);attempts.add(v['attempt_id'])
        self.assertEqual(len(attempts),44)
    def reject(self,key,value):
        v=fixture();v[key]=value
        with self.assertRaises((ValueError,TypeError)):c.validate(v,'AQUA3060')
    def test_old_compiled_runtime_rejected(self):self.reject('compiled_root_commit','0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e')
    def test_renamed_attempt_rejected(self):self.reject('attempt_id','new-attempt-02')
    def test_tenth_plus_one_slot_rejected(self):
        with self.assertRaises(ValueError):c.label('main_peers','AQUA3060','p10')
    def test_peer_retained_runtime_rejected(self):
        with self.assertRaises(ValueError):c.label('retained_main','MINIPC','serial')
    def test_plasticity_rejected(self):self.reject('plasticity_enabled',True)
    def test_scientific_matrix_rejected(self):self.reject('scientific_matrix_executed',True)
    def test_more_windows_test_rejected(self):self.reject('expected_test_ids',[c.TEST,'Other.Train'])
    def test_boolean_schema_rejected(self):self.reject('schema_version',True)
    def test_changed_wall_limit_rejected(self):
        v=copy.deepcopy(c.LIMITS);v['native_wall_seconds']+=1;self.reject('execution_limits',v)
    def test_changed_fingerprint_rejected(self):self.reject('runtime_fingerprint','0'*64)
    def test_other_metadata_rejected(self):
        v=fixture()['metadata_pointer'];v['archive_relative']='Seals/old-cpp25/pointer.archive.json';self.reject('metadata_pointer',v)
    def test_reference_escape_rejected(self):
        v=fixture()['primary_claim'];v['archive_relative']='Claims/../outside.json';self.reject('primary_claim',v)
    def test_source_change_does_not_create_new_primary_identity(self):
        v=fixture();identity=copy.deepcopy(v['primary_identity']);v['producer_root_commit']='f'*40;c.validate(v,'AQUA3060');self.assertEqual(v['primary_identity'],identity)
    def test_missing_producer_rejected(self):self.reject('producer_records',fixture()['producer_records'][:-1])
    def test_producer_bytes_checked(self):
        with tempfile.TemporaryDirectory(prefix='axone-qc-source-')as tmp:
            own=Path(tmp);v=fixture()
            for row in v['producer_records']:
                raw=b'# Source fixture only\n';(own/Path(row['workspace_path']).name).write_bytes(raw)
                row.update(canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())
            c.producers(v,own);(own/c.PRODUCERS[0]).write_bytes(b'# Changed\n')
            with self.assertRaises(ValueError):c.producers(v,own)

class NegativeSealScope(unittest.TestCase):
    def fixture(self):return dict(kind='axone_qualified_runtime_physical_control',schema_version=1,runtime_profile='retained_main',
        compiled_root_commit=q.PROFILES['retained_main']['root'],execution_node='AQUA3060',control_role='serial',
        expected_cases=1,selected_test_id=c.TEST,models_requested=True,models_executed=False,plasticity_enabled=False,
        scientific_matrix_executed=False,complete=False,native_checks_passed=False,error='Unstarted negative scope fixture')
    def check(self,value):
        with tempfile.TemporaryDirectory(prefix='axone-qc-negative-')as tmp:
            folder=Path(tmp);(folder/'result.json').write_text(json.dumps(value));return seal.terminal(folder,'native')
    def test_unstarted_failure_is_not_native_acceptance(self):
        r=self.check(self.fixture());self.assertEqual(r['process_closure'],'not_started');self.assertFalse(r['native_checks_passed'])
    def reject(self,key,value):
        v=self.fixture();v[key]=value
        with self.assertRaisesRegex(RuntimeError,'qualified_runtime_control_scope_changed'):self.check(v)
    def test_retained_peer_not_allowed(self):self.reject('execution_node','MINIPC')
    def test_plasticity_not_allowed(self):self.reject('plasticity_enabled',True)
    def test_other_test_not_allowed(self):self.reject('selected_test_id','Other.Train')
    def test_boolean_model_status_required(self):self.reject('models_executed',1)
    def test_unknown_profile_rejected(self):self.reject('runtime_profile','all')

if __name__=='__main__':unittest.main()
