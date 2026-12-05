"""Negative terminal documents cannot be promoted into old Native success."""
import importlib.util,json,sys,tempfile,unittest
from pathlib import Path
sys.dont_write_bytecode=True
s=importlib.util.spec_from_file_location('retained_seal',Path(__file__).with_name('Seal-Server15Attempt.py'))
seal=importlib.util.module_from_spec(s);s.loader.exec_module(seal)
def fixture():
    return dict(kind='axone_retained_main_native_result',schema_version=1,compiled_root_commit='63e99adf89d52de7105113ad8878ad35d3f44142',
        execution_node='AQUA3060',expected_cases=1,case_id='fixture',selected_test_id='P6Retained/AxoneRetainedMainEvaluation.ImportsFrozenPostCalModelAndMeasuresOnlyMissingWindows/fixture',
        models_requested=True,models_executed=False,training_executed=False,calibration_executed=False,original_native_execution_verified=False,
        original_runtime_uncertainty_preserved=True,complete=False,native_checks_passed=False,error='Scope fixture: no process started')
class RetainedSealScope(unittest.TestCase):
    def check(self,v):
        with tempfile.TemporaryDirectory(prefix='axone-retained-scope-')as tmp:
            p=Path(tmp);(p/'result.json').write_text(json.dumps(v));return seal.terminal(p,'native')
    def test_unstarted_failure_remains_negative(self):
        r=self.check(fixture());self.assertEqual(r['process_closure'],'not_started');self.assertFalse(r['native_checks_passed']);self.assertFalse(r['original_native_execution_verified'])
    def reject(self,key,value):
        v=fixture();v[key]=value
        with self.assertRaisesRegex(RuntimeError,'retained_main_native_scope_changed'):self.check(v)
    def test_old_root(self):self.reject('compiled_root_commit','0'*40)
    def test_other_node(self):self.reject('execution_node','MINIPC')
    def test_more_cases(self):self.reject('expected_cases',2)
    def test_other_test(self):self.reject('selected_test_id','Other.Train')
    def test_training(self):self.reject('training_executed',True)
    def test_calibration(self):self.reject('calibration_executed',True)
    def test_original_native_promotion(self):self.reject('original_native_execution_verified',True)
    def test_hidden_original_uncertainty(self):self.reject('original_runtime_uncertainty_preserved',False)
    def test_boolean_schema(self):self.reject('schema_version',True)
if __name__=='__main__':unittest.main()
