"""Provenance refusal fixtures; actual356 documents are also checked by qualification."""
import copy
import unittest
import portable_recovered_bundle_admission as p


def fixture():
    file=dict(bytes=10,sha256='a'*64)
    index=dict(kind='axone_portable_readiness21_bundle_index',schema_version=2,producer_root=p.WRITER,
        payload_producer_root=p.PAYLOAD,compiled_root=p.COMPILED,member_count=2,uncompressed_bytes=20,runtime_file_count=1,
        package=dict(name='readiness21.zip',**file),models_executed=False,native21_started=False,
        runtime_execution_allowed=False,full_P8_accepted=False,
        recovery=dict(kind='independent_closed_payload_verification',original_preparation_owner=dict(path=p.ORIGINAL,**file),
            original_preparation_complete=False,original_namespace_assertion_passed=False,original_failure_reclassified=False))
    contents=dict(producer_root=p.PAYLOAD,compiled_root=p.COMPILED,files={'a':file,'b':file},total_bytes=20,runtime_file_count=1)
    owner=dict(kind='axone_closed_readiness21_verification_owner',producer_root=p.WRITER,finished=True,complete=True,
        stop_reason=None,verification=dict(path=p.PROOF,**file),owned_job=dict(execution='completed',validity='valid',
            returncode=0,all_processes_closed=True,descendants_terminated=False,
            process_times=dict(creation_filetime='100',exit_filetime='200')))
    proof=dict(kind='axone_closed_readiness21_independent_verification',producer_root=p.WRITER,payload_producer_root=p.PAYLOAD,
        finished=True,complete=True,index_schema_version=2,tests=dict(tests_run=14,failures=0,errors=0,skipped=0),
        index=dict(path=r'E:\Nmsdk-AxoneTimeLearner-Exchange\Readiness21\326-03\index.json',**file),
        actual_source_functional_files=113542,zip_verification=dict(all_member_sha256_verified=True,
            all_crc_reads_completed=True,members=2,uncompressed_bytes=20,archive_record=copy.deepcopy(file)))
    for key in ('all_zip_member_sha256_verified','source_functional_bytes_equal_original',
                'retained_complete_signature_stable_since353','retained_full_byte_comparison353_reused',
                'original_negative_owner_preserved','all_eight_original_git_store_evidence_preserved',
                'runtime_artifacts_readmitted_without_execution','source_bundle_is_not_native_admission'):proof[key]=True
    for key in ('models_executed','compiler_executed','native21_started','full_P8_accepted','new_sdk_copied',
                'old_zip_repacked','original_failure_reclassified','original_namespace350_assertion_passed',
                'original_namespace350_cause_proven'):proof[key]=False
    original=dict(kind='axone_retained_readiness21_bundle_owner',finished=True,complete=False,models_executed=False,
        owned_job=dict(all_processes_closed=True,descendants_terminated=False,execution='process_error',validity='valid',
            returncode=1,process_times=dict(creation_filetime='134411539477325203',exit_filetime='134411574568139362')))
    return [index,contents,owner,proof,original],dict(index_record=file,proof_record=file,original_record=file)


class RecoveredAdmission(unittest.TestCase):
    def reject(self,mutate):
        values,kwargs=fixture();mutate(values,kwargs)
        with self.assertRaises((ValueError,KeyError)):p.admit(*values,**kwargs)

    def test_01_explicit_roots_preserve_original_failure(self):
        values,kwargs=fixture();result=p.admit(*values,**kwargs)
        self.assertNotEqual(result['index_writer_root'],result['payload_producer_root'])
        self.assertFalse(result['native_execution_admitted']);self.assertFalse(result['original_preparation_complete'])

    def test_02_legacy_schema1_refused(self):self.reject(lambda v,k:v[0].update(schema_version=1))
    def test_03_writer_cannot_be_replaced_by_payload(self):
        self.reject(lambda v,k:v[0].update(producer_root=p.PAYLOAD))
        self.reject(lambda v,k:v[0].update(compiled_root='f'*40))
    def test_04_payload_cannot_be_replaced_by_writer(self):self.reject(lambda v,k:v[1].update(producer_root=p.WRITER))
    def test_05_unfinished_owner_refused(self):self.reject(lambda v,k:v[2].update(finished=False))
    def test_06_negative_new_job_refused(self):self.reject(lambda v,k:v[2]['owned_job'].update(returncode=1))
    def test_07_forced_or_open_job_refused(self):
        for field,value in (('descendants_terminated',True),('all_processes_closed',False)):
            self.reject(lambda v,k:v[2]['owned_job'].update({field:value}))
    def test_08_missing_kernel_exit_refused(self):self.reject(lambda v,k:v[2]['owned_job']['process_times'].update(exit_filetime='0'))
    def test_09_exact_index_record_required(self):self.reject(lambda v,k:v[3]['index'].update(sha256='f'*64))
    def test_10_whole_zip_not_just_central_directory_required(self):self.reject(lambda v,k:v[3]['zip_verification'].update(all_member_sha256_verified=False))
    def test_11_full_source_scope_required(self):self.reject(lambda v,k:v[3].update(actual_source_functional_files=1))
    def test_12_original_cannot_be_promoted(self):self.reject(lambda v,k:v[4].update(complete=True))
    def test_13_cannot_claim_old_timestamp_cause_or_native_science(self):
        for key in ('original_namespace350_cause_proven','models_executed','native21_started','full_P8_accepted'):
            self.reject(lambda v,k:v[3].update({key:True}))
    def test_14_old_owner_record_and_kernel_identity_required(self):
        self.reject(lambda v,k:v[0]['recovery']['original_preparation_owner'].update(sha256='f'*64))
        self.reject(lambda v,k:v[4]['owned_job']['process_times'].update(creation_filetime='1'))


if __name__=='__main__':unittest.main()
