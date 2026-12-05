"""Synthetic negative seal fixtures authorize no C++ or model execution."""
import importlib.util,json,tempfile,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('host_seal',Path(__file__).with_name('Seal-Server15Attempt.py'))
seal=importlib.util.module_from_spec(s);s.loader.exec_module(seal)
def fixture():
    return dict(kind='axone_host_worker_cpp33_result',compiled_root_commit='b80d969ba8fdd93227673bb6a48047aa28b70c42',
        execution_node='MINIPC',expected_cases=33,models_executed=False,compiler_executed=False,
        scientific_execution_authorized=False,complete=False,native_checks_passed=False,error='Scope fixture: no process started')
class HostScope(unittest.TestCase):
    def check(self,value):
        with tempfile.TemporaryDirectory(prefix='axone-host-seal-')as tmp:
            path=Path(tmp);(path/'result.json').write_text(json.dumps(value));return seal.terminal(path,'native')
    def test_scoped_unstarted_failure_is_not_native(self):
        r=self.check(fixture());self.assertEqual(r['process_closure'],'not_started');self.assertFalse(r['native_checks_passed'])
        self.assertEqual(r['expected_cases'],33);self.assertFalse(r['models_executed'])
    def reject(self,key,value):
        v=fixture();v[key]=value
        with self.assertRaisesRegex(RuntimeError,'host_metadata_scope_changed'):self.check(v)
    def test_old_root(self):self.reject('compiled_root_commit','0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e')
    def test_old_count(self):self.reject('expected_cases',25)
    def test_model_execution(self):self.reject('models_executed',True)
    def test_compiler_execution(self):self.reject('compiler_executed',True)
    def test_scientific_authorization(self):self.reject('scientific_execution_authorized',True)
    def test_foreign_node(self):self.reject('execution_node','OTHER')
    def test_authority_cannot_impersonate_peer(self):self.reject('execution_node','AQUA3060')
if __name__=='__main__':unittest.main()
