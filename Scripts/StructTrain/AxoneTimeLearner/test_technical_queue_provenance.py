"""Faults in real captured metadata; none of these fixtures admit a model."""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import distributed_main_completion as c
import robustness_native_contract as native
import technical_queue_provenance as t
FIXTURE=Path(r'C:\Projects\nmsdk-axone-control\p7-successor279-source-qualification-01/fixture.json')
def fixture():
    value=json.loads(FIXTURE.read_bytes());return value['queue'],value['documents'],value['records']
class TechnicalQueueProvenance(unittest.TestCase):
    def reject(self,change):
        q,d,r=fixture();change(q,d,r)
        with self.assertRaises((ValueError,KeyError,TypeError)):c.technical_authority_handoff(q,d,r)
    def test_01_actual_lineage_does_not_close_the_scientific_matrix(self):
        q,d,r=fixture();proof=c.technical_authority_handoff(q,d,r);self.assertFalse(proof['scientific_matrix_complete']);self.assertFalse(q['complete'])
    def test_02_all_nineteen_records_are_required(self):self.reject(lambda q,d,r:r.pop())
    def test_03_another_queue_or_compiled_root_is_rejected(self):
        self.reject(lambda q,d,r:q.update(queue_source_commit='0'*40));self.reject(lambda q,d,r:q.update(compiled_root_commit='0'*40))
    def test_04_old250_and_236_negative_states_are_retained(self):
        self.reject(lambda q,d,r:d[0].update(complete=True));self.reject(lambda q,d,r:d[8].update(authority_implementation_commit='0'*40))
    def test_05_predecessor_bytes_cannot_be_substituted(self):self.reject(lambda q,d,r:q['predecessor'].update(sha256='f'*64))
    def test_06_fence_bytes_cannot_be_substituted(self):self.reject(lambda q,d,r:q['successor_fence'].update(bytes=1))
    def test_07_native_retries_and_runtime_promotion_are_rejected(self):
        self.reject(lambda q,d,r:q.update(native_retries_allowed=True));self.reject(lambda q,d,r:q.update(original_runtime_uncertainty_preserved=False))
    def test_08_full_numeric_barrier_is_retained(self):self.reject(lambda q,d,r:q.update(full_numeric_reading_still_required_for_every_group=False))
    def test_09_qualified_source_and_its_owner_are_both_required(self):
        self.reject(lambda q,d,r:d[9].update(source_tests_passed=49));self.reject(lambda q,d,r:d[10]['owned_job'].update(all_processes_closed=False))
    def test_10_source_check_failures_and_skips_cannot_be_hidden(self):self.reject(lambda q,d,r:d[9]['tests'].update(skipped=1))
    def test_11_fence_cannot_stop_a_model_or_change_a_claim(self):
        self.reject(lambda q,d,r:d[11].update(models_stopped=True));self.reject(lambda q,d,r:d[11].update(claims_modified=True))
    def test_12_pid_reuse_cannot_borrow_the_old_exit_proof(self):self.reject(lambda q,d,r:d[11]['target']['identity'].update(creation_filetime='1'))
    def test_13_fence_and_handoff_jobs_must_have_closed_naturally(self):
        self.reject(lambda q,d,r:d[12].update(descendants_terminated=True));self.reject(lambda q,d,r:d[13].update(registration_returncode=1))
    def test_14_the_exact_accepted_technical_receipt_is_required(self):self.reject(lambda q,d,r:r[14].update(sha256='f'*64))
    def test_15_technical_closure_cannot_attest_classification(self):self.reject(lambda q,d,r:d[14].update(classification_attested=True))
    def test_16_g06_cannot_be_renamed_to_a_complete_numeric_group(self):self.reject(lambda q,d,r:q['groups'][5].update(phase='complete'))
    def test_17_original_assignments_conditions_and_completed_rows_are_retained(self):
        self.reject(lambda q,d,r:q['groups'][6].update(condition_ids=[]));self.reject(lambda q,d,r:q['groups'][0].update(execution_node='AQUA3060'))
    def test_18_added_evidence_paths_are_exact(self):self.reject(lambda q,d,r:r[18].update(path='C:/foreign/claims.json'))
    def test_19_full_P7_registers_both_controls_and_all_nineteen_evidence_inputs(self):
        q,d,r=fixture();controls=[c.CTL/c.QUEUE_CONTROL,c.CTL/'qualified-science235-retained-first-owner-01/result.json']
        with patch.object(c,'prerequisites',return_value=(q,None,controls)),patch.object(c,'authority_evidence',return_value=r):
            self.assertEqual(len(native.completed_main_inputs(native.FULL)),21)
        self.assertIn('Scripts/StructTrain/AxoneTimeLearner/technical_queue_provenance.py',native.OWN)
    def test_20_real_incomplete_matrix_and_technical_group_still_block_all_P7(self):
        q,d,r=fixture()
        with patch.object(c,'read',side_effect=[q,{}]):
            with self.assertRaisesRegex(ValueError,'full_main_queue_not_closed'):c.prerequisites()
        q.update(finished=True,complete=True)
        with patch.object(c,'read',side_effect=[q,{}]):
            with self.assertRaisesRegex(ValueError,'full_main_queue_not_closed'):c.prerequisites()
if __name__=='__main__':unittest.main()
