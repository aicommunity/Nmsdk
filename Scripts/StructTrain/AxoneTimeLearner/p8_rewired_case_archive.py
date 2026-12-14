"""Strict closed archive contract for the two actual fixed-payload681 cases.

Startup binding proves identity and immutable input bytes, not runtime capture
or Train/Cal semantics. Closure and late capture are checked separately here.
"""
from pathlib import Path
from p8_peer_closed_transport import read,record,closed_actor

GIB=1024**3
BINDING_RECORD=dict(bytes=43677,sha256='add55b25797547dceb6589d3dc5684a3f1ffcc5f1eef9026056a63564be244de')
FP='d13bad1c6c23c97f424d3ca6ee37cd4b5e53b0e3f6d0b28a8ea202be5142077e'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
OWNER_LIMITS=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=198000)
NATIVE_LIMITS=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=187200)


def need(value,reason):
    if not value:raise ValueError('p8_rewired_case_archive_'+reason)


def bindings(path):
    need(record(path)==BINDING_RECORD,'exact_actual682_binding')
    value=read(path)
    need(value['kind']=='axone_P8_rewired681_execution_bindings' and value['schema_version']==1 and
        value['execution_node']=='AQUA3060' and value['source_root']=='34355c89e021243dce78ee024df216490a80b156' and
        len(value['cases'])==2 and value['models_executed'] is value['new_claims_created'] is value['new_reservations_created'] is
        value['scientific_TrainCal_complete'] is value['loaded_runtime_provenance_attested'] is value['full_P8_accepted'] is False,'metadata_binding_scope')
    return value


def member(root,name):
    relative=Path(name);need(not relative.is_absolute() and not relative.drive and '..' not in relative.parts,'relative_member')
    path=Path(root)/relative;need(path.resolve(strict=True).is_relative_to(Path(root).resolve(strict=True)),'contained_member')
    return path


def actor_expected(row):return dict(pid=row['pid'],creation_filetime=row['creation_filetime'],job=row['job_name'])


def immutable_scope(primary,expected,node):
    primary=Path(primary);origin=Path(expected['origin_primary']);a=expected['admission']
    for name,value in expected['frozen_records'].items():need(record(member(primary,name))==value,'original_frozen_member_'+name)
    first=read(primary/'first-native-claim.json');specification=read(primary/'gate-specification.json');runtime=read(primary/'runtime.json')
    need(first['kind']=='axone_P8_private_TrainCal_first_physical_claim' and first['schema_version']==2 and
        first['case_id']==expected['case_id'] and first['attempt_id']==expected['attempt_id'] and
        first['producer_root']==expected['source_root']==node['source_root'] and first['producer_bin']==expected['source_bin']==node['source_bin'] and
        first['physical_execution_sha256']==expected['physical_execution_sha256']==a['physical_execution_sha256'] and
        first['runtime_fingerprint']==runtime['runtime_fingerprint']==FP and first['execution_node']=='AQUA3060' and
        first['capacity_admission']==a['central_capacity_admission'] and first['technical_repeat_lineage']==a['technical_repeat_lineage'] and
        first['automatic_native_retry_allowed'] is first['independent_Test_available_to_training'] is first['full_P8_accepted'] is False,'exact_original_claim')
    coordinator=first['original_coordinator'];identity=coordinator['identity'];wanted=expected['owner_identity']
    need(identity==wanted and coordinator['actual_named_Job_membership'] is True and
        coordinator['current_kernel_identity']['creation_filetime']==wanted['creation_filetime'] and
        coordinator['kernel_limits']['flags']==8712 and coordinator['kernel_limits']['memory_bytes']==8*GIB and
        coordinator['kernel_limits']['maximum_processes']==32,'historical_real_child_membership')
    need(specification['kind']=='timelearner_native_test_gate' and specification['schema_version']==8 and
        specification['expected_test_ids']==[ID] and specification['maximum_wall_seconds']==187200 and
        specification['process_limits']==dict(memory_bytes=6*GIB,maximum_processes=16) and
        specification['cooperative_runtime_capture'] is True and specification['artifact_directories']=={} and
        first['data_inputs']==specification['data_inputs'] and len(specification['data_inputs'])==2,'exact_declared_two_input_gate')
    for row in specification['data_inputs']:
        rel=Path(row['path']).relative_to(origin);need(record(member(primary,rel))=={k:row[k] for k in ('bytes','sha256')},'original_private_input_bytes')
    launch=read(primary/'case-launch.json')
    need(launch['aggregate_binding']==first['aggregate_cohort_binding'] and launch['source_root']==node['source_root'] and
        launch['source_bin']==node['source_bin'] and Path(launch['primary'])==origin,'exact_original_aggregate_launch')
    return first,specification,runtime


def terminal(attempt):
    attempt=Path(attempt);node=bindings(attempt/'execution-binding.json')
    matches=[r for r in node['cases'] if r['attempt_id']==attempt.name];need(len(matches)==1,'declared_case_only');expected=matches[0]
    first,specification,runtime=immutable_scope(attempt,expected,node)
    owner=closed_actor(attempt/'owned-job',actor_expected(expected['owner_identity']),OWNER_LIMITS)
    native=closed_actor(attempt/'native-gate/process',actor_expected(expected['native_identity']),NATIVE_LIMITS)
    document=read(attempt/'result.json');closed_controller=read(attempt/'closed-controller.json')
    need(document['kind']=='axone_P8_rewired_R2_case' and document['schema_version']==1 and document['finished'] is True and
        document['case_id']==expected['case_id'] and document['attempt_id']==expected['attempt_id'] and
        document['producer_root']==node['source_root'] and document['producer_bin']==node['source_bin'] and
        document['physical_execution_sha256']==expected['physical_execution_sha256'] and
        document['first_claim_consumed'] is True and document['independent_Test_executed'] is document['full_P8_accepted'] is False,'closed_original_scientific_child')
    need(read(attempt/'owner.json')==owner['result']==closed_controller['actual_closed_owner'] and
        closed_controller['complete'] is True and closed_controller['Native_replayed'] is False,'actual_case_owner_closure')
    gate=read(attempt/'native-gate/result.json');need(document['gate']==gate and document['native_process']==native['result'],'same_final_native_and_gate')
    context=attempt/'execution-context';source=read(context/'source.json')
    need(source==node['source'] and len(source['files'])==13,'same_executed_source_context')
    for row in source['files']:need(record(member(context,row['name']))=={k:row[k] for k in ('bytes','sha256')},'executed_source_member')
    for name,value in node['parent_files'].items():need(record(member(attempt/'cohort-evidence',name))==value,'original_parent_evidence')
    need(runtime['runtime_fingerprint']==FP and native['request']['runtime']==runtime and
        native['identity']['runtime_fingerprint']==FP,'actual_executed_runtime_request')
    captured=(native['result']['cooperative_capture']=='completed' and native['result']['runtime_provenance']=='loaded_files_captured')
    if captured:
        process=attempt/'native-gate/process';ready=dict(kind='native_runtime_capture_ready',schema_version=2,
            pid=expected['native_identity']['pid'],creation_filetime=expected['native_identity']['creation_filetime'])
        need(read(process/'capture-ready.json')==ready and read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),'late_bound_capture_handshake')
        mappings=read(process/'loaded-files.json')
        need(len(mappings)==native['result']['observed_module_files'] and 0<len(mappings)<=128 and runtime['executable'] in mappings,'actual_observed_module_snapshot')
    for row in [runtime['executable'],runtime['app_ini'],*runtime['resolved_libraries'],*runtime['runtime_auxiliary_files'].values()]:
        need(record(attempt/'retained-runtime'/Path(row['path']).name)==dict(bytes=row['size'],sha256=row['sha256']),'retained_runtime_bytes')
    complete=(document['complete'] is True and owner['natural_success'] is True and captured and gate['validity']=='valid' and gate['assertion_status']=='passed')
    return dict(role='native',process_closure='bound_windows_job_closed',complete=document['complete'],
        execution_node='AQUA3060',execution_scope='P8_fixed_native_R2_technical_repeat',models_executed=True,
        validity=gate['validity'],assertion_status=gate['assertion_status'],actual_runtime_capture_complete=captured,
        full_numeric_TrainCal_reading_eligible=complete,scientific_reading_complete=False,full_P8_accepted=False,
        technical_repeat_lineage_preserved=True,scientific_verdict=None)