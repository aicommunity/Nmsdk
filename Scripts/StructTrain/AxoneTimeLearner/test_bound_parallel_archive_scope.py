"""Scope checks of archive parsing; never manufacture a positive Native result."""
import importlib.util,json,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('bound_parallel_seal',Path(__file__).with_name('Seal-Server15Attempt.py'))
seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
def fixture():
    return dict(kind='axone_bound_runtime_parallel_control',schema_version=1,
        compiled_root_commit='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e',execution_node='MINIPC',
        execution_scope='windows_bound_runtime_parallel_m4_v1',expected_cases=1,models_requested=True,
        models_executed=False,plasticity_enabled=False,scientific_matrix_executed=False,
        selected_test_id='P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen',
        complete=False,native_checks_passed=False,error='scope test only: no process started')
class BoundParallelArchiveScope(unittest.TestCase):
    def parse(self,value):
        with tempfile.TemporaryDirectory(prefix='axone-bound-parallel-seal-')as tmp:
            path=Path(tmp);(path/'result.json').write_text(json.dumps(value));return seal.terminal(path,'native')
    def test_scoped_unstarted_failure_remains_negative(self):
        status=self.parse(fixture());self.assertEqual(status['process_closure'],'not_started')
        self.assertFalse(status['native_checks_passed']);self.assertFalse(status['models_executed'])
    def reject(self,key,value):
        document=fixture();document[key]=value
        with self.assertRaisesRegex(RuntimeError,'bound_runtime_control_scope_changed'):self.parse(document)
    def test_rejects_unqualified_server15_parallel_scope(self):self.reject('execution_node','AQUA3060')
    def test_rejects_serial_profile_alias(self):self.reject('execution_scope','windows_bound_runtime_serial_m4_v1')
    def test_rejects_plasticity(self):self.reject('plasticity_enabled',True)
if __name__=='__main__':unittest.main()
