"""Admit an independently verified schema2 index, preserving failed origin350."""
import re

WRITER='43cad54766f8b73a145c70b4623736d01dd714cb'
PAYLOAD='ab92c207037ad6cb9b34869aea2ce2c52c709204'
COMPILED='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
ORIGINAL=r'C:\Projects\nmsdk-axone-control\retained-readiness350-owner-01\result.json'
PROOF=r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\closed-readiness356-01\verification.json'


def need(value,reason):
    if not value:raise ValueError('recovered_bundle_admission_'+reason)


def natural(job):
    need(job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int
         and job['returncode']==0 and job['all_processes_closed'] is True
         and job['descendants_terminated'] is False,'natural_closed_verifier')
    times=job['process_times']
    need(re.fullmatch('[0-9]+',times['creation_filetime']) is not None
         and re.fullmatch('[0-9]+',times['exit_filetime']) is not None
         and int(times['exit_filetime'])>int(times['creation_filetime'])>0,'actual_verifier_exit')


def admit(index,contents,owner,proof,original,*,index_record,proof_record,original_record):
    need(index['kind']=='axone_portable_readiness21_bundle_index' and type(index['schema_version']) is int
         and index['schema_version']==2,'schema2_required')
    need(index['producer_root']==proof['producer_root']==owner['producer_root']==WRITER
         and index['payload_producer_root']==proof['payload_producer_root']==contents['producer_root']==PAYLOAD,
         'separate_writer_and_payload')
    need(index['compiled_root']==contents['compiled_root']==COMPILED,'compiled_sdk_scope')
    need(owner['kind']=='axone_closed_readiness21_verification_owner' and owner['finished'] is True
         and owner['complete'] is True and owner['stop_reason'] is None,'completed_verifier_owner')
    natural(owner['owned_job'])
    need(proof['kind']=='axone_closed_readiness21_independent_verification' and proof['finished'] is True
         and proof['complete'] is True,'actual_independent_proof')
    need(owner['verification']==dict(path=PROOF,**proof_record)
         and proof['index']==dict(path=r'E:\Nmsdk-AxoneTimeLearner-Exchange\Readiness21\326-03\index.json',**index_record),
         'exact_verified_documents')
    need(proof['index_schema_version']==2 and proof['tests']==dict(tests_run=14,failures=0,errors=0,skipped=0),
         'actual_qualification_count')
    for key in ('all_zip_member_sha256_verified','source_functional_bytes_equal_original',
                'retained_complete_signature_stable_since353','retained_full_byte_comparison353_reused',
                'original_negative_owner_preserved','all_eight_original_git_store_evidence_preserved',
                'runtime_artifacts_readmitted_without_execution','source_bundle_is_not_native_admission'):
        need(proof[key] is True,'required_verification:'+key)
    need(proof['actual_source_functional_files']==113542,'full_source_scope')
    for key in ('models_executed','compiler_executed','native21_started','full_P8_accepted',
                'new_sdk_copied','old_zip_repacked','original_failure_reclassified',
                'original_namespace350_assertion_passed','original_namespace350_cause_proven'):
        need(proof[key] is False,'unpromoted_proof:'+key)
    for key in ('models_executed','native21_started','runtime_execution_allowed','full_P8_accepted'):
        need(index[key] is False,'unpromoted_index:'+key)
    need(index['member_count']==len(contents['files']) and index['uncompressed_bytes']==contents['total_bytes']
         and index['runtime_file_count']==contents['runtime_file_count'],'same_contents_inventory')
    zip_proof=proof['zip_verification']
    need(zip_proof['all_member_sha256_verified'] is True and zip_proof['all_crc_reads_completed'] is True
         and zip_proof['members']==index['member_count'] and zip_proof['uncompressed_bytes']==index['uncompressed_bytes']
         and zip_proof['archive_record']=={k:index['package'][k] for k in ('bytes','sha256')},'full_closed_zip_payload')
    recovery=index['recovery']
    need(recovery['kind']=='independent_closed_payload_verification'
         and recovery['original_preparation_owner']==dict(path=ORIGINAL,**original_record)
         and recovery['original_preparation_complete'] is False
         and recovery['original_namespace_assertion_passed'] is False
         and recovery['original_failure_reclassified'] is False,'original_failure_not_relabelled')
    need(original['kind']=='axone_retained_readiness21_bundle_owner' and original['finished'] is True
         and original['complete'] is False and original['models_executed'] is False,'real_failed_original_owner')
    old=original['owned_job']
    need(old['all_processes_closed'] is True and old['descendants_terminated'] is False
         and old['execution']=='process_error' and old['validity']=='valid' and old['returncode']==1
         and old['process_times']['creation_filetime']=='134411539477325203'
         and old['process_times']['exit_filetime']=='134411574568139362','real_original_closed_job')
    return dict(index_writer_root=WRITER,payload_producer_root=PAYLOAD,index_schema_version=2,
        independent_closed_payload_verified=True,original_preparation_complete=False,
        original_failure_reclassified=False,native_execution_admitted=False,full_P8_accepted=False)
