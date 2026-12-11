"""Pure immutable derivation of the two failed652 cases for the fixed native payload.

No I/O, allocation, claim creation or process start. Execution metadata may
change; original scientific inputs/parameters and the consumed lineage cannot.
"""
import copy
import hashlib
import json
from pathlib import PureWindowsPath

GIB=1024**3
FP='d13bad1c6c23c97f424d3ca6ee37cd4b5e53b0e3f6d0b28a8ea202be5142077e'
REALM='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
SDK_ROOT='fd6950fad4623217ed9661ad6aca8c5d676f0c8e'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
NATIVE=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=187200)
CHILD=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=198000)
PRIMARY=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*1024**2,minimum_free_bytes=64*GIB,guard_poll_seconds=1.)
ORIGINALS={
 'seq':dict(bytes=43039,sha256='891e1369d9ebd9ab1b3b7d034e388f37f380956726ed8bafdf104fa580c3e397',key='cbf78575b95b9433259526ba34cacdcb90ce629f6a77864dbff5c09bc0c9bccf',schedule='complete_sessions',error='arbor_sequence_controller_attachment_failed'),
 'roundrobin':dict(bytes=43084,sha256='1c9685c9fbc033df37b672496e69ccbdeea9080e7bbeef5c95ad32d71e3b9ade',key='e4056def5fda3c16ae5d9c293bb79bdf9dcef7f02ecdd5f49d53016804ec0307',schedule='safe_step_round_robin',error='arbor_interleaved_attachment_failed')}
ROOT=PureWindowsPath(r'E:\Nmsdk-AxoneTimeLearner-Data')


def need(value,reason):
    if not value:raise ValueError('p8_rewired_R2_'+reason)


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def candidate(raw,label,authority,lineage,manifest):
    need(label in ORIGINALS and type(raw) is bytes,'declared_original_pair')
    old=ORIGINALS[label]
    need(len(raw)==old['bytes'] and hashlib.sha256(raw).hexdigest()==old['sha256'],'exact_original647_bytes')
    original=json.loads(raw);case='p8s_span25_r02_cyclic_o0_uniform_managed_'+label
    need(original['id']==original['native_case_id']==case and original['schedule']==old['schedule'] and original['planned_physical_execution_sha256']==old['key'],'original_condition_identity')
    need(manifest['runtime_fingerprint']==FP and authority['kind']=='axone_p8_fixed_payload_runtime_admission' and authority['schema_version']==1 and
        authority['runtime_fingerprint']==FP and set(authority['evidence'])=={'attachment665','construction667','numerical675','longwall676'} and
        authority['scientific_result_attested'] is False,'explicit_fixed_payload_authority')
    need(lineage['kind']=='axone_p8_closed_preTrain_attachment_failure' and lineage['original_physical_execution_sha256']==old['key'] and
        lineage['original_configuration']['bytes']==old['bytes'] and lineage['original_configuration']['sha256']==old['sha256'] and
        lineage['original_claim_consumed'] is True and lineage['original_Train_windows']==0 and
        lineage['original_error']==old['error'] and lineage['automatic_retry_allowed'] is False,'closed652_consumed_lineage')
    physical=dict(kind='axone_p8_fixed_native_R2_technical_repeat',schema_version=1,
        original_condition={k:old[k] for k in ('bytes','sha256')},schedule=original['schedule'],
        training_binding=original['training_binding'],calibration_declaration=original['calibration_declaration'],
        source_evaluation_record=original['source_evaluation_record'],
        payload=dict(executable_sha256=manifest['executable']['sha256'],INI_sha256=manifest['app_ini']['sha256'],
            library_sha256=sorted(row['sha256'] for row in manifest['resolved_libraries']),windows_backend_sha256=manifest['windows_backend']['sha256']))
    key=hashlib.sha256(canonical(physical)).hexdigest();need(key!=old['key'],'fixed_payload_new_physical_identity')
    value=copy.deepcopy(original)
    value.update(actual_runtime_authority=copy.deepcopy(authority),actual_resource_ticket=None,repaired_runtime_fingerprint=FP,
        native_attempt_id='p8-traincal679-n15-span25-r02-managed-'+label+'-01',planned_physical_execution_sha256=key,
        runtime_execution_allowed=False,technical_repeat_lineage=copy.deepcopy(lineage),technical_repeat_physical_definition=physical,
        technical_repeat_of_preTrain_failure=True,automatic_native_retry_allowed=False)
    value['wall_time_envelope']['qualified_runtime_fingerprint']=FP
    for field in ('training_binding','calibration_declaration','source_evaluation_record','factors','schedule','topology'):
        need(canonical(value[field])==canonical(original[field]),'unchanged_scientific_'+field)
    return value


def promote(raw,label,authority,lineage,manifest,admission):
    value=candidate(raw,label,authority,lineage,manifest);ticket=admission['ticket']
    need(ticket['attempt_id']==value['native_attempt_id'] and ticket['case_id']==value['id'] and ticket['reserved_bytes']==8*GIB and
        ticket['root_commit']==REALM and ticket['purpose']=='native' and ticket['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and
        ticket['volume_serial']=='CC129017' and PureWindowsPath(ticket['disk_root'])==ROOT,'new_exact_reserved_ticket')
    value.update(runtime_execution_allowed=True,actual_resource_ticket=copy.deepcopy(admission))
    return value


def validate(value,raw,label,authority,lineage,manifest,admission,*,claim_exists):
    need(claim_exists is False,'permanent_claim_absent')
    need(canonical(value)==canonical(promote(raw,label,authority,lineage,manifest,admission)),'exact_promoted_derivation')
    need(value['independent_Test_available_to_training'] is False and value['Train_reexecution_allowed'] is False and
        value['actual_native_execution_performed'] is False,'no_accepted_Train_or_Test_reexecution')
    return True