"""Eight seal-scope checks using the two actual new peer results; no models."""
import copy,importlib.util,json,socket,tempfile,unittest
from pathlib import Path
BASE=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\NativeChecks')
spec=importlib.util.spec_from_file_location('bound_peer_seal',Path(__file__).with_name('Seal-Server15Attempt.py'))
seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
def result(tag):return BASE/('main-evaluation-admission-full-0af2f8e0-'+tag+'-01')
class BoundMetadataScope(unittest.TestCase):
    def test_actual_n08(self):self.actual('n08','MINIPC')
    def test_actual_n14(self):self.actual('n14','RYZEN7-5825U')
    def actual(self,tag,node):
        status=seal.terminal(result(tag),'native')
        self.assertTrue(status['native_checks_passed']);self.assertEqual(status['execution_node'],node)
        self.assertEqual(status['expected_cases'],25);self.assertEqual(status['process_closure'],'bound_windows_job_closed')
        self.assertFalse(status['models_executed']);self.assertEqual(status['execution_scope'],'cpp_metadata_only')
    def reject(self,key,value):
        document=json.loads((result('n14')/'result.json').read_bytes());document[key]=value
        with tempfile.TemporaryDirectory(prefix='axone-bound-seal-')as tmp:
            folder=Path(tmp);(folder/'result.json').write_text(json.dumps(document))
            with self.assertRaisesRegex(RuntimeError,'bound_metadata_scope_changed'):seal.terminal(folder,'native')
    def test_rejects_old_root(self):self.reject('compiled_root_commit','2afbe2145151b9f11f9a93649ec1d3a34cb1ae77')
    def test_rejects_old_count(self):self.reject('expected_cases',17)
    def test_rejects_model_execution(self):self.reject('models_executed',True)
    def test_rejects_compiler_execution(self):self.reject('compiler_executed',True)
    def test_rejects_scientific_authorization(self):self.reject('scientific_execution_authorized',True)
    def test_rejects_other_node(self):self.reject('execution_node','AQUA3060')
if __name__=='__main__':
    assert socket.gethostname().upper()=='AQUA3060'
    unittest.main()
