"""Bind the closed original562 cohost Train/Cal without another Native run.

This primary was written directly on15E. Its controller's final marker follows
whole owner closure. Closed infrastructure failures remain archivable; capture
and scientific acceptance are separate and never inferred from that marker.
"""
import os
from pathlib import Path
import traceback

from p8_peer_closed_transport import read,record,ref,closed_actor

GIB=1024**3
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
C=Path(r'C:\Projects\nmsdk-axone-control')
SOURCE562='361ad6b607aafe1003e8c577906cba76a123615a'
BIN562='8bdd688b8174276fd5fda29f52555faad6a19b2e'
CASE='p8s_span200_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-traincal562-n15-span200-r01-cohost-01'
KEY='1bdd7498889960dd58f818fe57da3fe773fe9325294d97033df2b9a0209c0ecb'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
OWNER=dict(pid=14980,creation_filetime='134414366793768688',job='Local\\AxoneWorker-9b3e51d0-97a9-4df6-b796-513db0dd9730')
NATIVE=dict(pid=17156,creation_filetime='134414366926078411',job='Local\\TimeLearner-13f27d9f-ba9c-4f00-9318-18f50daef0f8')
OWNER_LIMITS=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800)
NATIVE_LIMITS=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000)
CONFIG=dict(bytes=39950,sha256='542d1b73bddc9ff37f4083d1ae168b5a92eaf6cbc3f90558de6a9845b4902031')


def need(condition,reason):
    if not condition:raise ValueError('p8_cohost_traincal200_archive_'+reason)


def claim_identity(claim,attempt,identity):
    """Check retained original live observation, without querying a stale PID."""
    need(claim['kind']=='axone_P8_private_TrainCal_first_physical_claim' and claim['schema_version']==2 and
        claim['producer_root']==SOURCE562 and claim['producer_bin']==BIN562 and claim['case_id']==CASE and
        claim['attempt_id']==ATTEMPT and claim['execution_node']=='AQUA3060' and claim['physical_execution_sha256']==KEY and
        claim['runtime_fingerprint']==FP and claim['exact_Git_configuration']==CONFIG and
        claim['automatic_native_retry_allowed'] is claim['independent_Test_available_to_training'] is claim['full_P8_accepted'] is False,
        'exact_original_schema2_claim')
    observed=claim['original_coordinator'];kernel=observed['current_kernel_identity']
    need(observed['kind']=='axone_current_owned_coordinator_observation' and observed['schema_version']==1 and
        observed['identity']==identity and identity['pid']==OWNER['pid'] and identity['creation_filetime']==OWNER['creation_filetime'] and
        identity['job_name']==OWNER['job'] and kernel['creation_filetime']==identity['creation_filetime'] and
        Path(kernel['executable'])==Path(identity['executable']) and observed['actual_named_Job_membership'] is True and
        observed['process_created_or_stopped_by_this_function'] is observed['models_executed_by_this_function'] is False,
        'original_kernel_identity_and_named_Job')
    limits=observed['kernel_limits']
    need(limits['flags']==8712 and limits['memory_bytes']==8*GIB and limits['maximum_processes']==32 and
        0<=limits['peak_job_memory_bytes']<=8*GIB,'original_kernel_limits')
    need(observed['request']==ref(attempt/'owned-job/request.json') and
        observed['identity_record']==ref(attempt/'owned-job/owned-process.json') and
        claim['original_gate_specification']==ref(attempt/'gate-specification.json'),'exact_original_owner_and_gate_references')


def terminal(attempt):
    attempt=Path(attempt);document=read(attempt/'result.json')
    need(document['kind']=='axone_windows_cohost_p8_traincal_native_gate' and document['schema_version']==1 and
        document['execution_node']=='AQUA3060' and document['execution_scope']=='P8_first_private_span200_TrainCal_server15_cohost' and
        document['case_id']==CASE and document['attempt_id']==ATTEMPT and document['expected_cases']==1 and
        document['selected_test_id']==ID and document['producer_root']==SOURCE562 and document['producer_bin']==BIN562 and
        document['finished'] is True and (document['complete'] is True or bool(document.get('error'))),'exact_terminal_cohost_scope')
    need(attempt==D/'NativeChecks'/ATTEMPT,'original_direct15E_primary')
    for key in ('independent_Test_executed','Train25_reexecuted','compiler_executed','scientific_reading_complete','full_P8_accepted'):
        need(document[key] is False,'no_unearned_scope_'+key)
    marker=read(attempt/'closed-controller.json')
    owner=closed_actor(attempt/'owned-job',OWNER,OWNER_LIMITS)
    need(marker['complete'] is True and marker['producer_root']==SOURCE562 and marker['producer_bin']==BIN562 and
        marker['actual_closed_owner']==owner['result']==read(attempt/'owner.json') and marker['case_result']==ref(attempt/'result.json') and
        marker['case_complete']==document['complete'] and marker['Native_replayed'] is marker['scientific_reading_complete'] is False and
        marker['seal_quantity_and_independent_reading_still_required'] is True,'whole_closed_controller_before_archive')
    context=attempt/'execution-context';source=read(context/'source.json')
    need(source['root_commit']==SOURCE562 and source['bin_commit']==BIN562 and len(source['files'])==8,'actual_execution_source_pair')
    names=set()
    for row in source['files']:
        name=row['name'];need(Path(name).name==name and name not in names and
            record(context/name)=={k:row[k] for k in ('bytes','sha256')},'every_execution_source_byte');names.add(name)
    need(read(context/'source-packet-verification.json')['complete'] is True,'finite_execution_source_packet_checked')
    protocol=read(context/'protocol.json')
    need(protocol['kind']=='axone_P8_peer562_first_span200_cohost_TrainCal' and protocol['node']=='AQUA3060' and
        protocol['case_id']==CASE and protocol['attempt_id']==ATTEMPT and protocol['physical_execution_sha256']==KEY and
        protocol['actual_configuration']==CONFIG and protocol['native_limits']==NATIVE_LIMITS and protocol['limits']==OWNER_LIMITS,
        'actual_declared_original_protocol')
    need(document['native_launch_consumed'] is True and document['physical_execution_sha256']==KEY,'first_claim_was_consumed')
    claim=read(attempt/'first-native-claim.json');claim_identity(claim,attempt,owner['identity'])
    need(record(D/'PrimaryClaims/P8PrivateTrainCal'/KEY/'first-native-claim.json')==record(attempt/'first-native-claim.json'),
        'unchanged_permanent_first_claim')
    manifest=read(attempt/'runtime.json');need(manifest['runtime_fingerprint']==FP,'original_c1_runtime')
    issues=[];native=None;known=[];other=[];gate=None
    try:
        from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json,source_closure
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
        verify_runtime(manifest)
        need(runtime_content_identity(manifest)==manifest['runtime_identity'] and digest_json(manifest['runtime_identity'])==FP and
            source_closure(C.parent/'nmsdk-axone-sdks/p8-longwall516-01')==manifest['source_closure'],'unchanged_scientific_content_and_clean_SDK')
        need(owner['request']['entry']==file_record(C/'run-span200-cohost-traincal562.py') and
            owner['request']['arguments']==['--worker'],'actual_owner_entry')
        admission=read(D/'Reviews/p8-span200-cohost561-admission-01/cohost-admission.json')
        need(claim['central561_admission']==ref(D/'Reviews/p8-span200-cohost561-admission-01/cohost-admission.json') and
            claim['capacity_admission']==admission['central_capacity_admission'] and admission['complete'] is True,'original561_admission')
        specification=read(attempt/'gate-specification.json')
        need(specification['schema_version']==8 and specification['expected_test_ids']==[ID] and specification['maximum_wall_seconds']==108000 and
            specification['process_limits']==dict(memory_bytes=6*GIB,maximum_processes=16) and
            specification['cooperative_runtime_capture'] is True and specification['artifact_directories']=={} and
            specification['worker_lock']==str(D/'Locks/p8-n15-cohost-native.lock') and
            specification['runtime_manifest']==str(attempt/'runtime.json') and specification['data_inputs']==claim['data_inputs'] and
            [r['name'] for r in specification['data_inputs']]==['P8_private_train_cal_case','P8_receiver_reference'],'exact_original_two_input_gate')
        for row,name in zip(specification['data_inputs'],('runtime-case.json','receiver-reference.json')):
            need(Path(row['path'])==attempt/'inputs'/name and record(row['path'])=={k:row[k] for k in ('bytes','sha256')} and
                record(attempt/'native-gate/native-inputs'/row['name'])==record(row['path']),'exact_private_and_staged_inputs')
        need(record(attempt/'inputs/runtime-case.json')==CONFIG,'unchanged_original_runtime_configuration')
        native=closed_actor(attempt/'native-gate/process',NATIVE,NATIVE_LIMITS)
        need(native['request']['runtime']==manifest and native['request']['arguments']==['--gtest_filter='+ID,
            '--gtest_output=xml:'+str(attempt/'native-gate/native.xml'),'--timelearner-capture-directory',str(attempt/'native-gate/process')],
            'actual_native_request_runtime_and_case')
        gate=read(attempt/'native-gate/result.json')
        need(gate==document['gate'] and native['result']==document['native_process'] and
            audit_junit(attempt/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_actual_passing_or_failed_JUnit_body')
        before,after=[read(attempt/'native-gate'/n) for n in ('data-inputs-before.json','data-inputs-after.json')]
        need(before==after and before['source_bytes_unchanged'] is before['staged_bytes_unchanged'] is True,'original_and_staged_inputs_unchanged')
        process=attempt/'native-gate/process';identity=native['identity']
        ready=dict(kind='native_runtime_capture_ready',schema_version=2,pid=identity['pid'],creation_filetime=identity['creation_filetime'])
        need(read(process/'capture-ready.json')==ready and read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),
            'actual_kernel_bound_late_capture')
        mappings,boundary=read(process/'loaded-files.json'),read(process/'boundary-loaded-files.json')
        need(type(mappings) is list and type(boundary) is list and 1<=len(boundary)<=len(mappings)<=128 and
            len(mappings)==native['result']['observed_module_files'] and read(process/'partial-loaded-files.json')==mappings and
            all(row in mappings for row in boundary),'actual_complete_point_in_time_mapping_set')
        declared={Path(v['path']).name.casefold():v for v in [manifest['executable'],*manifest['resolved_libraries']]}
        for row in mappings:
            need(file_record(Path(row['path']))==row,'actual_mapped_bytes_on_server15');key=Path(row['path']).name.casefold()
            if key in declared:
                need(os.path.samefile(row['path'],declared[key]['path']) and row['size']==declared[key]['size'] and
                    row['sha256']==declared[key]['sha256'],'loaded_private_declared_code_bytes');known.append(row)
            else:other.append(row)
        need(any(os.path.samefile(row['path'],manifest['executable']['path']) for row in boundary),'actual_boundary_executable')
        need(native['result']['cooperative_capture']=='completed' and native['result']['runtime_provenance']=='loaded_files_captured',
            'complete_native_capture_provenance')
        guard=document['resource_report'];preflight=read(attempt/'resource-preflight.json');memory=guard['cohost_memory_guard']
        need(guard['stop_requested'] is guard['process_termination_performed_by_this_guard'] is False and
            guard['limits']['maximum_wall_seconds']==guard['wall_ownership']['actual_Native_wall_seconds']==108000 and
            guard['wall_ownership']['legacy_constructor_wall_projection']==86400 and preflight['own_cohost_lane_held'] is True and
            preflight['original525_locks_or_limits_modified'] is preflight['original525_global_native_lock_acquired'] is False and
            memory['actual_OS_provider'] is memory['only_own_cancel_file_written'] is True and
            memory['process_termination_performed_by_this_guard'] is False and memory['lane']==protocol['cohost_lane'],
            'actual_own_cohost_guard_and_unchanged_original525_lane')
    except Exception:issues.append(dict(scope='native_provenance',error=traceback.format_exc()))
    positive=(not issues and owner['natural_success'] and owner['reported_peak_within_budget'] and native is not None and
        native['natural_success'] and native['reported_peak_within_budget'] and gate['validity']=='valid' and gate['assertion_status']=='passed' and
        document['complete'] is document['native_checks_passed'] is True)
    return dict(role='native',process_closure='bound_windows_job_closed',execution_node='AQUA3060',
        execution_scope='P8_first_private_span200_TrainCal_server15_cohost',complete=document['complete'],native_checks_passed=document['native_checks_passed'],
        process_evidence=({k:native['result'][k] for k in ('execution','validity','runtime_provenance','cooperative_capture')}
            if native is not None else dict(execution='not_attested',validity='not_attested',runtime_provenance='not_attested',cooperative_capture='not_attested')),
        positive_closed_Native_evidence_complete=positive,provenance_issues=issues,
        reported_models_executed=document['models_executed'],negative_outcomes_preserved=True,
        actual_known_code_mappings=known,other_actual_mappings=other,mappings_are_point_in_time_or_poll_set_not_lifetime_closure=True,
        independent_TrainCal_data_semantics_read=False,independent_Test_performed=False,full_P8_accepted=False,scientific_verdict=None)
