"""Corruption checks of the new import semantics; no NModel is created."""
import copy
import unittest
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
from test_retained_postcal_parent import fixture as document_fixture
from test_retained_postcal_state import fixture as state_fixture
import retained_postcal_import as p


def fixture():
    v=document_fixture();v[1]['M']=4
    v[7]['missing_windows']=[dict(id='test'+str(i)) for i in range(1,266)]
    summary=p.documents.audit_documents(*v,canonical,1.)
    owner,proof,ref=state_fixture();row=proof['cases'][0];row.update(summary)
    state=p.states.state(ref,row)
    status=dict(role='native',native_checks_passed=False,process_closure='bound_windows_job_closed',
        complete=True,validity='valid',process_evidence=dict(execution='process_error',
            runtime_provenance='loaded_files_captured',cooperative_capture='completed'))
    job=dict(execution='process_error',returncode=1,all_processes_closed=True,descendants_terminated=False)
    return [state,status,job,v[7],v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[8],v[9],canonical,1.]


class PostCalImport(unittest.TestCase):
    def reject(self,edit):
        x=fixture();edit(x)
        with self.assertRaises((ValueError,KeyError)):p.semantic(*x)

    def test_01_actual_import_semantics_does_not_promote_p6(self):
        result=p.semantic(*fixture())
        self.assertIs(result['original_p6_native_execution_verified'],False)
        self.assertIs(result['original_p6_complete_test_attested'],False)

    def test_02_captured_runtime_is_preserved_for_first_nine(self):
        s=fixture()[1]
        for i in range(60,69):p.original_status(s,i)

    def test_03_missing_runtime_for_case069_remains_explicit(self):
        s=fixture()[1];s.update(complete=False,validity=None)
        s['process_evidence'].update(validity='invalid_or_incomplete',runtime_provenance=None,cooperative_capture=None)
        p.original_status(s,69)

    def test_04_captured_runtime_cannot_be_downgraded(self):
        self.reject(lambda x:x[1]['process_evidence'].update(runtime_provenance=None))

    def test_05_missing_runtime_cannot_be_promoted(self):
        with self.assertRaises(ValueError):p.original_status(fixture()[1],69)

    def test_06_native_success_cannot_be_declared(self):
        self.reject(lambda x:x[1].update(native_checks_passed=True))

    def test_07_original_process_error_is_required(self):
        self.reject(lambda x:x[1]['process_evidence'].update(execution='completed'))
        self.reject(lambda x:x[2].update(execution='completed'))

    def test_08_open_or_forced_original_is_rejected(self):
        self.reject(lambda x:x[2].update(all_processes_closed=False))
        self.reject(lambda x:x[2].update(descendants_terminated=True))

    def test_09_success_and_boolean_returncode_are_rejected(self):
        self.reject(lambda x:x[2].update(returncode=0))
        self.reject(lambda x:x[2].update(returncode=True))

    def test_10_incomplete_numeric_readback_is_rejected(self):
        self.reject(lambda x:x[3].update(analysis_complete=False))
        self.reject(lambda x:x[3].update(numeric_identity_audit_complete=False))

    def test_11_changed_archive_or_identity_is_rejected(self):
        self.reject(lambda x:x[9].update(dynamic_checkpoint=True))
        self.reject(lambda x:x[9].update(physical_identity={}))

    def test_12_threshold_and_calibration_are_frozen(self):
        self.reject(lambda x:x[8].update(threshold=.5))
        self.reject(lambda x:x[10].update(state='Confirmed'))

    def test_13_complete_original_test_cannot_be_invented(self):
        self.reject(lambda x:x[3].update(complete_test_attested=True))

    def test_14_missing_window_partition_must_match_state(self):
        self.reject(lambda x:x[0].update(original_missing_windows=264))

    def test_15_source_clock_is_preserved(self):
        self.reject(lambda x:x[5].update(frequency_hz=4000))

    def test_16_different_case_cannot_be_imported(self):
        self.reject(lambda x:x[4].update(id='other'))

    def test_17_rejected_windows_and_gaps_cannot_be_dropped(self):
        self.reject(lambda x:x[0].update(original_rejected_windows=[dict(id='test182')]))
        self.reject(lambda x:x[0].update(original_clock_gaps=[dict(id='test182')]))

    def test_18_inventory_mode_is_explicit_not_truthy(self):
        for v in (None,1,'yes',[]):
            with self.assertRaisesRegex(ValueError,'explicit_inventory_mode'):
                p.read_parent(None,{},None,None,full=v)


if __name__=='__main__':unittest.main()
