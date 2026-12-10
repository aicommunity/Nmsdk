"""Bind retained physical cases to independently qualified long-wall runtime.

This changes execution metadata only. Train/Cal inputs, physical keys and the
separate Evaluation declaration retain their historical identities. Promotion
still needs a real disk admission and the controller's permanent first claim.
"""
import copy
import re

import p8_repaired_runtime_binding as repaired

legacy=repaired.legacy
BASE=legacy.training.BASE+'P8/longwall-runtime-candidates-v1/'
FINGERPRINT='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
SOURCE520='2062fcc31a738c58d555eb09df8c954ef590d93d'
BIN520='46ca4bb1994b2a6ff6dbe340042d460b1020fd2f'
SDK_ROOT='fd6950fad4623217ed9661ad6aca8c5d676f0c8e'
BACKEND_SHA='b526c4ee7fccc3271752bcb7f120a6a78a9a74f4124b09e93992eb4808f9de58'
PLATFORM_PROOF=dict(bytes=1140,sha256='5c9dabfe9df7e06894fc3d34fb97e157bac909673619303c162e28c62a5dc762')
FIELDS={'kind','schema_version','producer_root','previous_runtime_authority',
    'runtime_manifest','platform_reader','platform_owner'}


def need(condition,reason):
    if not condition:raise ValueError('p8_longwall_runtime_'+reason)


def validate_authority(value,load_reference):
    need(type(value) is dict and set(value)==FIELDS and value['kind']=='axone_p8_actual520508493_runtime_binding' and
        value['schema_version']==1 and type(value['producer_root']) is str and re.fullmatch('[0-9a-f]{40}',value['producer_root']),
        'authority_schema')
    previous=value['previous_runtime_authority'];repaired.validate_authority(previous,load_reference)
    for key in ('runtime_manifest','platform_reader','platform_owner'):legacy.reference(value[key])
    need({k:value['platform_reader'][k] for k in ('bytes','sha256')}==PLATFORM_PROOF,'exact_accepted520_proof')
    manifest,proof,owner=[load_reference(value[k]) for k in ('runtime_manifest','platform_reader','platform_owner')]
    need(legacy.natural(owner) and owner['process_times']['creation_filetime']=='134413994984590620' and
        owner['process_times']['exit_filetime']=='134413995450823414' and
        owner['job_name']=='Local\\AxoneWorker-0ec3ce5c-babb-4a92-b3fb-8bada9518d94','actual_closed520')
    need(proof['complete'] is proof['finished'] is True and proof['producer_root']==SOURCE520 and proof['producer_bin']==BIN520 and
        proof['runtime_fingerprint']==manifest['runtime_fingerprint']==FINGERPRINT and proof['runtime_manifest']==value['runtime_manifest'] and
        proof['platform_capability_qualified'] is proof['closed_actual_Native_independently_read'] is
        proof['explicit_backend_and_flags_verified'] is proof['old_and_new_SDKs_unchanged'] is
        proof['same_executable_DLLs_and_compiler'] is proof['only_four_INI_paths_changed'] is True and
        proof['declared_Native_wall_seconds']==108000 and proof['observed_modules']==45 and
        proof['models_executed'] is proof['compiler_executed'] is proof['Native_executed'] is
        proof['new_claims_created'] is proof['scientific_case_execution_admitted'] is proof['full_P8_accepted'] is False and
        proof['case_resource_and_first_claim_admissions_still_required'] is True,'independent_platform_not_scientific_acceptance')
    flags=manifest['build_flags'];old=load_reference(previous['runtime_manifest'])
    need(flags['windows_wall_budget_policy']=='bounded_7day_v1' and flags['windows_maximum_wall_seconds']=='604800' and
        flags['windows_backend_sha256']==manifest['windows_backend']['sha256']==BACKEND_SHA and
        flags['SDK_projection_root']==SDK_ROOT and flags['previous_runtime_fingerprint']==repaired.FINGERPRINT and
        flags['compiled_test_root']==repaired.SOURCE507 and manifest['source_closure']['root']['head']==SDK_ROOT,
        'qualified_clean_backend_and_compiled_basis')
    need(manifest['executable']['sha256']==old['executable']['sha256'] and manifest['compiler']==old['compiler'] and
        [r['sha256'] for r in manifest['resolved_libraries']]==[r['sha256'] for r in old['resolved_libraries']],
        'same_physical_model_code')
    return dict(runtime_fingerprint=FINGERPRINT,platform520_qualified=True,maximum_wall_seconds=604800,
        physical_model_binary_code_unchanged=True,scientific_case_admission_attested=False)


def envelope(source):
    value=repaired.envelope(source)
    value.update(current_windows_backend_maximum_wall_seconds=604800,
        current_backend_admits_declared_TrainCal=value['Native_maximum_wall_seconds']<=604800,
        separately_qualified_long_wall_backend_required=False,qualified_backend_source_root=SDK_ROOT,
        qualified_runtime_fingerprint=FINGERPRINT)
    return value


def candidate(source,authority,load_reference,load_input,source_ref):
    value=repaired.candidate(source,authority['previous_runtime_authority'],load_reference,load_input,source_ref)
    validate_authority(authority,load_reference)
    value.update(actual_runtime_authority=copy.deepcopy(authority),repaired_runtime_fingerprint=FINGERPRINT,
        wall_time_envelope=envelope(source),platform_qualification_is_not_case_admission=True)
    return value


def validate_candidate(value,source,authority,load_reference,load_input,source_ref):
    need(value==candidate(source,authority,load_reference,load_input,source_ref),'candidate_changed')
    return True


def promote(value,admission,*,attempt_id,case_id,minimum_bytes):
    need(value['new_TrainCal_execution_allowed'] is True and value['existing_Train_requires_retained_continuation'] is False and
        value['planned_physical_execution_sha256']!=repaired.RETAINED_TRAIN_KEY and value['permanent_physical_claim_must_be_absent'] is True,
        'accepted_Train_must_not_be_reexecuted')
    need(value['actual_runtime_authority']['kind']=='axone_p8_actual520508493_runtime_binding' and
        value['repaired_runtime_fingerprint']==FINGERPRINT and value['wall_time_envelope']==envelope(value) and
        value['wall_time_envelope']['current_backend_admits_declared_TrainCal'] is True,'qualified_longwall_runtime_required')
    # The capacity registry identifies the established storage realm (686dbaf1),
    # independently of the clean execution SDK projection (fd6950fa).
    return legacy.promote(value,admission,attempt_id=attempt_id,case_id=case_id,minimum_bytes=minimum_bytes)
