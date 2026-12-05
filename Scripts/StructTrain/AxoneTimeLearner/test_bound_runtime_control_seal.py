"""Archive scope checks only; synthetic inputs cannot attest Native execution."""
import importlib.util,json,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('bound_control_seal',Path(__file__).with_name('Seal-Server15Attempt.py'))
seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
def fixture():
    return dict(kind='axone_bound_runtime_physical_control',schema_version=1,
        compiled_root_commit='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e',execution_node='MINIPC',
        execution_scope='windows_bound_runtime_serial_m4_v1',expected_cases=1,models_requested=True,
        models_executed=False,plasticity_enabled=False,scientific_matrix_executed=False,
        selected_test_id='P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen',
        complete=False,native_checks_passed=False,error='scope test: no process was started')
class BoundRuntimeArchiveScope(unittest.TestCase):
    def check(self,value):
        with tempfile.TemporaryDirectory(prefix='axone-bound-control-seal-')as tmp:
            path=Path(tmp);(path/'result.json').write_text(json.dumps(value));return seal.terminal(path,'native')
    def test_scoped_unstarted_failure_stays_negative(self):
        status=self.check(fixture());self.assertEqual(status['process_closure'],'not_started')
        self.assertFalse(status['native_checks_passed']);self.assertFalse(status['models_executed'])
    def reject(self,key,value):
        document=fixture();document[key]=value
        with self.assertRaisesRegex(RuntimeError,'bound_runtime_control_scope_changed'):self.check(document)
    def test_rejects_plasticity(self):self.reject('plasticity_enabled',True)
    def test_rejects_scientific_matrix(self):self.reject('scientific_matrix_executed',True)
    def test_rejects_old_root(self):self.reject('compiled_root_commit','2afbe2145151b9f11f9a93649ec1d3a34cb1ae77')
    def test_rejects_another_test(self):self.reject('selected_test_id','Other.Train')
    def test_rejects_another_count(self):self.reject('expected_cases',25)
    def test_rejects_boolean_schema(self):self.reject('schema_version',True)
if __name__=='__main__':unittest.main()
