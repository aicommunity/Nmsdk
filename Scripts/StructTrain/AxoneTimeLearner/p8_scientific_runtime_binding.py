"""Bind retained P8 sources to real closed491/493 evidence, without models.

A candidate is not executable. Promotion additionally needs an actual native
capacity admission supplied by the owning controller before its permanent claim.
The physical first-execution key excludes publication and resource metadata.
"""
import copy
import re

import p8_private_scientific_case as source_case
import p8_training_input_bindings as training

BASE=training.BASE+'P8/scientific-runtime-candidates-v1/'
FINGERPRINT='7378aa812719cf1d0f5346555c9ed8b24eb86dd5fa53d591e283b66aabd5c18c'
SOURCE491='2167762ac792aa938c12cf09924e552d2e57dca7'
SOURCE493='9ef96f3613628b77903cb2b032f0034e4c5f8661'
REFERENCE_SHA='577c04fa3014f970f7c7e23d7aa1e4e64bd6303ab8be85d43b43a5459572b726'
TRAIN_ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
AUTHORITY_FIELDS={'kind','schema_version','runtime_manifest','artifact_proof','artifact_owner',
    'constructor_controller','constructor_reader','receiver_archive','producer_root'}


def need(condition,reason):
    if not condition:raise ValueError('p8_scientific_runtime_'+reason)


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False


def reference(ref):
    need(type(ref) is dict and set(ref)=={'path','bytes','sha256'} and type(ref['path']) is str and ref['path'] and
        type(ref['bytes']) is int and ref['bytes']>0 and type(ref['sha256']) is str and re.fullmatch('[0-9a-f]{64}',ref['sha256']),'actual_file_reference')


def validate_authority(value,load_reference):
    need(type(value) is dict and set(value)==AUTHORITY_FIELDS and value['kind']=='axone_p8_actual491493_runtime_binding' and
        value['schema_version']==1 and type(value['producer_root']) is str and re.fullmatch('[0-9a-f]{40}',value['producer_root']),'authority_schema')
    for key in AUTHORITY_FIELDS-{'kind','schema_version','producer_root'}:reference(value[key])
    manifest=load_reference(value['runtime_manifest']);proof=load_reference(value['artifact_proof']);owner=load_reference(value['artifact_owner'])
    need(natural(owner) and owner['process_times']['creation_filetime']=='134413715403532641' and
        owner['process_times']['exit_filetime']=='134413722112655443' and
        owner['job_name']=='Local\\AxoneWorker-9202a8d5-0737-44f5-a80b-d853f13df917','actual_closed491')
    need(proof['complete'] is proof['finished'] is True and proof['producer_root']==SOURCE491 and
        proof['runtime_fingerprint']==manifest['runtime_fingerprint']==FINGERPRINT and proof['runtime_manifest']==value['runtime_manifest'] and
        proof['materialized_git_blobs']==647 and proof['linked_objects']==96 and proof['compiled489_units']==2 and proof['repeated_codegen_units']==0 and
        proof['consumed_headers']==1423 and TRAIN_ID in proof['required_linked_ids'] and
        proof['compiler_executed'] is proof['models_executed'] is proof['executable_invoked'] is False and
        proof['base_sdk_unchanged'] is proof['backend_contract_checked'] is proof['qt_conf_bound_in_flags'] is True,'actual_artifact_admission')
    need(manifest['build_flags']['role']=='axon_P8_scientific_traincal_and_evaluation_scoped_extension' and
        manifest['build_flags']['compiled_test_root']=='182ed352f7e3bf4a6764ad2e2c42d67e11a8364e','actual_scientific_runtime')
    controller=load_reference(value['constructor_controller']);reader=load_reference(value['constructor_reader'])
    need(controller['complete'] is controller['finished'] is controller['native_checks_passed'] is controller['quantity_settled'] is True and
        controller['physical_calculations']==0 and controller['reader_proof']==value['constructor_reader'],'actual_constructor_terminal')
    actors=[('native_job','134413724927881272','134413725287736880','d6f426cf-08a6-4522-9681-e939e8e5d9ad'),
            ('seal_job','134413725288002149','134413725308440278','020a56ee-2c2e-451c-ba86-8d087b365e4b'),
            ('reader_job','134413725309013162','134413725326386125','0084385b-ab15-46aa-9d55-bbb39d37b98a')]
    for name,created,exited,guid in actors:
        job=controller[name];need(natural(job) and job['process_times']['creation_filetime']==created and
            job['process_times']['exit_filetime']==exited and job['job_name']=='Local\\AxoneWorker-'+guid,'actual_closed493_'+name)
    need(reader['complete'] is True and reader['controls_run']==6 and len(set(reader['controls']))==6 and
        reader['native_replayed'] is False and reader['physical_calculations']==0 and reader['full_P8_accepted'] is False,'actual_independent_constructor_reader')
    reading=reader['reading'];need(reading['complete'] is True and reading['receivers_read']==31 and reading['private_ports_read']==124 and
        reading['waveforms_observed'] is reading['training_observed'] is reading['scientific_P8_complete'] is False and
        [r['receiver_count'] for r in reading['sizes']]==[1,2,4,8,16] and all(r['cold_symmetric'] is True for r in reading['sizes']),'all_five_constructor_sizes')
    need(value['receiver_archive']['sha256']==REFERENCE_SHA,'exact_P5_receiver_archive')
    # Binary archive bytes are hashed by the I/O owner, not interpreted here.
    return dict(runtime_fingerprint=FINGERPRINT,source491=SOURCE491,source493=SOURCE493,training_test_id=TRAIN_ID,
        constructor_sizes=[1,2,4,8,16],physical_calculations_performed_by_this_binding=0)


def candidate(value,authority,load_reference,load_input,source_ref):
    source_case.validate(value,load_input);reference(source_ref);validate_authority(authority,load_reference)
    need(value['kind']=='axone_p8_private_train_cal_source' and value['runtime_execution_allowed'] is False and
        value['independent_Test_available_to_training'] is False and value['actual_runtime_authority'] is value['actual_resource_ticket'] is value['actual_parent_archive'] is None,'unexecuted_source_case')
    result=copy.deepcopy(value);result.update(kind='axone_p8_private_train_cal_runtime_candidate',
        actual_runtime_authority=copy.deepcopy(authority),source_case_record=copy.deepcopy(source_ref),
        runtime_execution_allowed=False,actual_resource_ticket=None,actual_native_execution_performed=False,
        runtime_candidate_requires_permanent_physical_claim=True)
    result['outstanding']=[name for name in value['outstanding'] if name not in (
        'qualified_runtime_and_actual_M4_constructor','source_to_runtime_authority_binding')]
    return result


def validate_candidate(value,source,authority,load_reference,load_input,source_ref):
    need(value==candidate(source,authority,load_reference,load_input,source_ref),'candidate_changed')
    return True


def promote(value,admission,*,attempt_id,case_id,minimum_bytes):
    """Caller has just verified candidate and pool.admit; no I/O/claim here."""
    need(value['kind']=='axone_p8_private_train_cal_runtime_candidate' and value['runtime_execution_allowed'] is False and
        value['actual_resource_ticket'] is None and value['independent_Test_available_to_training'] is False,'candidate_for_promotion')
    need(re.fullmatch('[a-z][a-z0-9-]{1,95}',attempt_id) and re.fullmatch('[a-z0-9_]+',case_id) and
        type(minimum_bytes) is int and minimum_bytes>0,'native_identity_and_quantity')
    ticket=admission['ticket']
    need(admission['kind']=='axone_main_disk_admission' and admission['schema_version']==1 and
        ticket['kind']=='axone_main_disk_reservation' and ticket['attempt_id']==attempt_id and ticket['case_id']==case_id and
        ticket['purpose']=='native' and ticket['reserved_bytes']>=minimum_bytes and
        ticket['root_commit']=='686dbaf1267f2844f9eab939038617f0e9f7ae5c' and
        ticket['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and ticket['volume_serial']=='CC129017' and
        admission['native_worker_lock_still_required'] is True,'actual_native_capacity_admission')
    result=copy.deepcopy(value);result.update(kind='axone_p8_private_train_cal_case',runtime_execution_allowed=True,
        actual_resource_ticket=copy.deepcopy(admission),native_attempt_id=attempt_id,native_case_id=case_id)
    need(result['planned_physical_execution_sha256']==value['planned_physical_execution_sha256'],'physical_identity_unchanged_by_resources')
    return result
