"""Bind unchanged P8 physics to admitted508 without replaying construction.

Old491/493 records remain evidence for the original constructor. Explicit Git
source equivalence binds that evidence to new507 code; it does not claim that
new scientific TrainCal/Evaluation bodies have been scientifically accepted.
Candidates still require real capacity admission and a permanent first claim.
"""
import copy
import math
import re

import p8_scientific_runtime_binding as legacy

BASE=legacy.training.BASE+'P8/repaired-runtime-candidates-v1/'
FINGERPRINT='8ac2cb1013b10420c77243cd03cf9a247dc2a78023e245abd6a21c7956ddb610'
SOURCE508='2fe3ec73260418c213e7d806078882b7d5c9e7b6'
BIN508='51287375def9821bae7bcce12de49c85416bef18'
SOURCE507='7b1fb7cf99e6b243780e16aa1d9d0dc284d788f3'
OLD_COMPILED='182ed352f7e3bf4a6764ad2e2c42d67e11a8364e'
RETAINED_TRAIN_KEY='aa91496520451ad8e3741c35955429b1f7967cd5b33d8b8e3037608be5c4a20d'
FIELDS={'kind','schema_version','producer_root','runtime_manifest','artifact_proof','artifact_owner',
    'previous_runtime_authority','constructor_source_equivalence'}
SECTIONS={'ScientificFiles_header','fixture_SetUp_Fresh_Load','symmetric_constructor_body'}


def need(condition,reason):
    if not condition:raise ValueError('p8_repaired_runtime_'+reason)


def validate_authority(value,load_reference):
    need(type(value) is dict and set(value)==FIELDS and value['kind']=='axone_p8_actual508493_runtime_binding' and
        value['schema_version']==1 and type(value['producer_root']) is str and re.fullmatch('[0-9a-f]{40}',value['producer_root']),
        'authority_schema')
    previous=value['previous_runtime_authority'];legacy.validate_authority(previous,load_reference)
    for key in ('runtime_manifest','artifact_proof','artifact_owner','constructor_source_equivalence'):legacy.reference(value[key])
    manifest,proof,owner,equality=[load_reference(value[key]) for key in
        ('runtime_manifest','artifact_proof','artifact_owner','constructor_source_equivalence')]
    need(legacy.natural(owner) and owner['process_times']['creation_filetime']=='134413842152306607' and
        owner['process_times']['exit_filetime']=='134413846191675599' and
        owner['job_name']=='Local\\AxoneWorker-168e6358-d8d0-494c-9704-c00e2ae4edbe','actual_closed508')
    need(proof['complete'] is proof['finished'] is True and proof['producer_root']==SOURCE508 and proof['producer_bin']==BIN508 and
        proof['runtime_fingerprint']==manifest['runtime_fingerprint']==FINGERPRINT and proof['runtime_manifest']==value['runtime_manifest'] and
        proof['materialized_git_blobs']==647 and proof['linked_objects']==96 and proof['new507_codegen_units']==1 and
        proof['reused_Evaluation489_objects']==1 and proof['repeated_codegen_units']==0 and proof['consumed_headers']==1495 and
        legacy.TRAIN_ID in proof['required_linked_ids'] and proof['compiler_executed'] is proof['models_executed'] is
        proof['executable_invoked'] is proof['native_execution_allowed'] is False and
        proof['base_sdk_unchanged'] is proof['backend_contract_checked'] is True,'actual508_artifact_admission')
    flags=manifest['build_flags']
    need(flags['compiled_test_root']==SOURCE507 and flags['role']=='axon_P8_scientific_traincal_and_evaluation_scoped_extension' and
        flags['Cal_continuation_without_Train']=='true' and flags['new_codegen_units']=='1' and flags['repeated_codegen_units']=='0',
        'actual_repaired_runtime_not_previous491')
    need(equality['kind']=='axone_p8_retained_constructor_source_equivalence' and equality['schema_version']==1 and
        equality['complete'] is True and equality['previous_compiled_root']==OLD_COMPILED and equality['current_compiled_root']==SOURCE507 and
        equality['previous_constructor_controller']==previous['constructor_controller'] and
        equality['previous_constructor_reader']==previous['constructor_reader'] and
        equality['constructor_reexecuted'] is equality['model_calculations'] is False and
        equality['new_TrainCal_or_Evaluation_scientifically_accepted'] is False and
        equality['full_Train_body_unchanged'] is equality['Cal_body_unchanged'] is equality['explicit_post_Train_Reset_present'] is True,
        'explicit_retained_constructor_basis')
    sections=equality['equal_sections'];need(type(sections) is dict and set(sections)==SECTIONS,'complete_constructor_source_scope')
    for row in sections.values():
        need(type(row) is dict and set(row)=={'previous','current'} and row['previous']==row['current'] and
            type(row['previous']['bytes']) is int and row['previous']['bytes']>0 and
            type(row['previous']['sha256']) is str and re.fullmatch('[0-9a-f]{64}',row['previous']['sha256']),
            'constructor_source_changed')
    return dict(runtime_fingerprint=FINGERPRINT,source508=SOURCE508,compiled_source507=SOURCE507,
        constructor493_evidence_reused=True,source_equivalence_checked=True,new_models_executed=0,
        scientific_TrainCal_or_Evaluation_acceptance_attested=False)


def envelope(value,*,seconds_per_window=400.,slowdown_factor=1.5):
    """Resource limit from declared maxima; never change the physical horizon."""
    need(type(seconds_per_window) in (int,float) and math.isfinite(seconds_per_window) and seconds_per_window>=400 and
        type(slowdown_factor) in (int,float) and math.isfinite(slowdown_factor) and slowdown_factor>=1.5,'measured_wall_margin')
    windows=value['maximum_train_windows']+value['fresh_joint_windows']+value['maximum_Cal_windows']
    need(windows*30001==value['maximum_total_root_samples'],'declared_whole_TrainCal_budget')
    wall=math.ceil(windows*seconds_per_window*slowdown_factor)
    evaluation=math.ceil(value['later_evaluation_windows']*seconds_per_window*slowdown_factor)
    need(wall+10800<=7*86400 and evaluation+10800<=7*86400,'backend_whole_job_wall_limit')
    return dict(kind='axone_p8_prospective_whole_execution_limits',schema_version=1,
        declared_TrainCal_windows=windows,declared_TrainCal_root_samples=value['maximum_total_root_samples'],
        observed_reference='Cal510_window0_to2_320_321_369_seconds',seconds_per_window=seconds_per_window,slowdown_factor=slowdown_factor,
        Native_maximum_wall_seconds=wall,outer_maximum_wall_seconds=wall+10800,
        separate_evaluation_windows=value['later_evaluation_windows'],separate_evaluation_maximum_wall_seconds=evaluation,
        evaluation_included_in_TrainCal_admission=False,physical_frequency_hz=20000,physical_end_tick=30000,
        current_windows_backend_maximum_wall_seconds=86400,current_backend_admits_declared_TrainCal=wall<=86400,
        separately_qualified_long_wall_backend_required=wall>86400,
        measured_on_additional_node=False,node_specific_resource_admission_still_required=True)


def candidate(source,authority,load_reference,load_input,source_ref):
    # The qualified old pure generator validates all six source records and the
    # original source/constructor chain. Its original runtime remains history.
    original=legacy.candidate(source,authority['previous_runtime_authority'],load_reference,load_input,source_ref)
    validate_authority(authority,load_reference)
    result=copy.deepcopy(original);retained=source['planned_physical_execution_sha256']==RETAINED_TRAIN_KEY
    result.update(actual_runtime_authority=copy.deepcopy(authority),
        repaired_runtime_fingerprint=FINGERPRINT,retained_constructor_evidence_reused=True,
        new_TrainCal_execution_allowed=not retained,Train_reexecution_allowed=False,
        existing_Train_requires_retained_continuation=retained,permanent_physical_claim_must_be_absent=not retained,
        wall_time_envelope=envelope(source))
    return result


def validate_candidate(value,source,authority,load_reference,load_input,source_ref):
    need(value==candidate(source,authority,load_reference,load_input,source_ref),'candidate_changed')
    return True


def promote(value,admission,*,attempt_id,case_id,minimum_bytes):
    need(value['new_TrainCal_execution_allowed'] is True and value['existing_Train_requires_retained_continuation'] is False and
        value['planned_physical_execution_sha256']!=RETAINED_TRAIN_KEY and value['permanent_physical_claim_must_be_absent'] is True,
        'accepted_Train_must_not_be_reexecuted')
    need(value['actual_runtime_authority']['kind']=='axone_p8_actual508493_runtime_binding' and
        value['repaired_runtime_fingerprint']==FINGERPRINT,'current_runtime_required')
    need(value['wall_time_envelope']==envelope(value) and value['wall_time_envelope']['current_backend_admits_declared_TrainCal'] is True,
        'whole_execution_exceeds_current_backend_requires_qualified_extension')
    return legacy.promote(value,admission,attempt_id=attempt_id,case_id=case_id,minimum_bytes=minimum_bytes)
