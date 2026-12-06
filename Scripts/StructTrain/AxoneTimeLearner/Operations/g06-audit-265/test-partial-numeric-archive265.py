"""Archive format checks only; synthetic metadata, no neuron or trace execution."""
import copy,importlib.util,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('partial_numeric_archive265_tests',Path(__file__).with_name('partial-numeric-archive265.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
def fixture():
    rows=[dict(id=f'cal{i}',phase='Characterization')for i in range(17)]+[dict(id='test0',phase='independent_Test')]
    missing=[dict(id=f'test{i}',phase='independent_Test')for i in range(1,257)]+[dict(id=f'historical{i}',phase='historical_matrix')for i in range(8)]+[dict(id='target-replay',phase='cold_target_replay')]
    result=dict(kind=module.KIND,schema_version=1,analysis_complete=True,finished=True,numeric_identity_audit_complete=True,original_failure_preserved=True,
        original_runtime_provenance_status_unchanged=True,ledger_reconstruction_declared=True,original_runtime_root='b80d969ba8fdd93227673bb6a48047aa28b70c42',
        case_id='axone_span200_c1000pf_ns_hetero_s05_b2048',checked_windows=rows,derived_window_ledger=[dict(id=row['id'])for row in rows],
        actual_windows=18,progress_windows=18,candidate_windows=18,actual_samples=18*30001,original_indexed_windows=18,
        original_complete_sample_windows=18,original_actual_source_presentations=19,missing_windows=missing,
        calibration=dict(confirmed=False,threshold=1.),original_process=dict(all_processes_closed=True,execution='process_error',returncode=1))
    result.update({k:False for k in('model_executed','new_training','new_calibration','native_execution_verified','complete_test_attested','classification_attested','new_native_execution_authorized')})
    return result
class Registration(unittest.TestCase):
    def test_accepts_only_analysis_status(self):
        status=module.validate(fixture());self.assertEqual(status['role'],'analysis');self.assertNotIn('native_checks_passed',status)
    def test_rejects_each_false_promotion(self):
        for key in('model_executed','new_training','new_calibration','native_execution_verified','complete_test_attested','classification_attested','new_native_execution_authorized'):
            with self.subTest(key=key):
                value=fixture();value[key]=True
                with self.assertRaisesRegex(ValueError,'false_native_or_test_promotion'):module.validate(value)
    def test_rejects_unfinished_numeric_reading(self):
        value=fixture();value['analysis_complete']=False
        with self.assertRaisesRegex(ValueError,'complete_numeric_reading'):module.validate(value)
    def test_rejects_missing_window_omission(self):
        value=fixture();value['missing_windows'].pop()
        with self.assertRaisesRegex(ValueError,'explicit_missing_windows'):module.validate(value)
    def test_rejects_repeated_or_skipped_prefix(self):
        value=fixture();value['checked_windows'][-1]['id']='test1'
        with self.assertRaisesRegex(ValueError,'proper_original_prefix'):module.validate(value)
    def test_rejects_reordered_ledger(self):
        value=fixture();value['derived_window_ledger'].reverse()
        with self.assertRaisesRegex(ValueError,'ledger_order'):module.validate(value)
    def test_rejects_partial_Cal(self):
        value=fixture();value['checked_windows'][0]['phase']='Candidate'
        with self.assertRaisesRegex(ValueError,'proper_original_prefix'):module.validate(value)
    def test_rejects_false_sample_count(self):
        value=fixture();value['actual_samples']-=1
        with self.assertRaisesRegex(ValueError,'sample_counts'):module.validate(value)
    def test_rejects_unclosed_original(self):
        value=fixture();value['original_process']['all_processes_closed']=False
        with self.assertRaisesRegex(ValueError,'closed_original_failure'):module.validate(value)
    def test_preserves_input_document(self):
        value=fixture();before=copy.deepcopy(value);module.validate(value);self.assertEqual(value,before)
if __name__=='__main__':unittest.main()
