"""Closed activity archive checks; numerical science remains a separate read.

A startup binding must be published and independently pinned by the consumer's
protocol. File presence or an untrusted binding cannot confer provenance.
"""
from pathlib import Path
from p8_peer_closed_transport import read,record,closed_actor

GIB=1024**3
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
PROBE_ID='AxoneArborEvaluationDecoder.PreservesM4BitsAndPrimaryProjection'
OWNER=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800)
NATIVE=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000)


def need(value,reason):
    if not value:raise ValueError('p8_activity_archive_'+reason)


def member(root,name):
    root=Path(root);relative=Path(name)
    need(not relative.is_absolute() and not relative.drive and '..' not in relative.parts,'relative_archive_member')
    path=root/relative;need(path.resolve(strict=True).is_relative_to(root.resolve(strict=True)),'contained_archive_member')
    return path


def actor(identity):
    return dict(pid=identity['pid'],creation_filetime=identity['creation_filetime'],job=identity['job_name'])


def bindings(path,*,trusted_record=None,execution_node='AQUA3060'):
    need(execution_node in ('AQUA3060','MINIPC'),'explicit_supported_execution_node')
    if trusted_record is None:
        policy=read(Path(__file__).parent/'protocol.json')
        trusted_record=policy['activity_binding_record']
    need(record(path)==trusted_record,'consumer_pinned_execution_binding')
    value=read(path)
    need(value['kind']=='axone_P8_activity_execution_bindings' and value['schema_version']==1 and
        value['execution_node']==execution_node and 1<=len(value['cases'])<=20 and
        value['scientific_completion_attested'] is False,'actual_started_activity_cases_only')
    need(len({r['attempt_id'] for r in value['cases']})==len(value['cases']),'unique_actual_attempts')
    for row in value['cases']:
        need(row['admission']['attempt_id']==row['attempt_id'] and row['admission']['case_id']==row['case_id'] and
             row['admission']['method'] in ('activity_plastic','activity_frozen') and
             row['admission']['execution_node']==execution_node,'bound_actual_activity_admission')
        need(row['owner_identity']['pid']!=row['native_identity']['pid'] and
             row['owner_identity']['creation_filetime']!=row['native_identity']['creation_filetime'],
             'distinct_observed_owner_and_native')
    return value


def immutable_scope(primary,expected,*,diagnostic_probe=False,execution_node='AQUA3060'):
    need(execution_node in ('AQUA3060','MINIPC') and (not diagnostic_probe or execution_node=='AQUA3060'),
         'explicit_science_node_and_original_probe_only')
    primary=Path(primary);origin=Path(expected['origin_primary']);a=expected['admission']
    need(a['execution_node']==execution_node,'admission_execution_node')
    for name,value in expected['frozen_records'].items():
        need(record(member(primary,name))==value,'frozen_actual_startup_'+name)
    first=read(primary/'first-native-claim.json');spec=read(primary/'gate-specification.json')
    native_id=PROBE_ID if diagnostic_probe else ID
    claim_kind='axone_P8_activity_archive_probe_claim' if diagnostic_probe else 'axone_P8_activity_TrainCal_first_physical_claim'
    need(first['kind']==claim_kind and first['schema_version']==2 and
         first['case_id']==a['case_id'] and first['attempt_id']==a['attempt_id'] and
         first['physical_execution_sha256']==a['physical_execution_sha256'] and
         first['runtime_fingerprint']==FP and first['execution_node']==execution_node and
         first['automatic_native_retry_allowed'] is first['independent_Test_available_to_training'] is False,
         'one_actual_activity_first_claim')
    need(first['original_coordinator']['identity']==expected['owner_identity'] and
         first['original_coordinator']['actual_named_Job_membership'] is True and
         first['original_coordinator']['kernel_limits']['memory_bytes']==8*GIB and
         first['original_coordinator']['kernel_limits']['maximum_processes']==32,'actual_production_owner')
    need(first['capacity_admission']==a['central_capacity_admission'] and read(primary/'accepted-admission.json')==a,
         'same_published_admission_and_original_ticket')
    launch=read(primary/'case-launch.json')
    need(launch['case_id']==a['case_id'] and launch['attempt_id']==a['attempt_id'] and
         Path(launch['primary'])==origin and launch['configuration_workspace_path']==a['generated_config_workspace_path'] and
         launch['configuration_record']==a['runtime_case'],'same_declared_configuration_and_origin')
    need(spec['kind']=='timelearner_native_test_gate' and spec['schema_version']==8 and
         spec['expected_test_ids']==[native_id] and spec['maximum_wall_seconds']==108000 and
         spec['process_limits']==dict(memory_bytes=6*GIB,maximum_processes=16) and
         spec['cooperative_runtime_capture'] is True and spec['artifact_directories']=={} and
         first['data_inputs']==spec['data_inputs'] and len(spec['data_inputs'])==2,'exact_two_input_native_gate')
    inputs={r['name']:r for r in spec['data_inputs']}
    need(set(inputs)=={'P8_private_train_cal_case','P8_receiver_reference'},'complete_private_input_roster')
    for value in inputs.values():
        relative=Path(value['path']).relative_to(origin)
        need(record(member(primary,relative))=={k:value[k] for k in ('bytes','sha256')},'actual_unchanged_input')
    config=primary/'inputs/runtime-case.json'
    need(record(config)=={k:a['runtime_case'][k] for k in ('bytes','sha256')},'exact_Git_configuration')
    value=read(config);t=value['training_binding']['receiver_targets'][0]
    need(value['training_binding']['method']==a['method'] and t['teacher_enabled'] is False and
         t['local_feedback_enabled'] is True and t['plasticity_enabled'] is (a['method']=='activity_plastic') and
         value['independent_Test_available_to_training'] is False,'activity_mode_without_teacher_or_Test')
    need(value['runtime_execution_allowed'] is (not diagnostic_probe),'explicit_science_or_nonexecuting_probe_input')
    return first,spec


def terminal(primary,*,execution_node='AQUA3060',peer_wrapper=False):
    need(type(peer_wrapper) is bool and (not peer_wrapper or execution_node=='MINIPC'),
         'explicit_MINIPC_producer_wrapper_contract')
    primary=Path(primary).resolve(strict=True)
    binding=bindings(primary/'activity-binding.json',execution_node=execution_node)
    diagnostic_probe=binding.get('profile')=='archive_probe'
    if diagnostic_probe:
        policy=read(Path(__file__).parent/'protocol.json')
        need(policy['kind']=='axone_P8_activity_archive_probe_reader' and policy['models_allowed'] is
             policy['scientific_dispatch_admitted'] is False,'probe_cannot_be_consumed_as_scientific_archive')
    else:need(binding.get('profile','activity_TrainCal')=='activity_TrainCal','supported_scientific_archive_profile')
    rows=[r for r in binding['cases'] if r['attempt_id']==primary.name]
    need(len(rows)==1,'one_consumer_bound_actual_attempt');expected=rows[0]
    first,spec=immutable_scope(primary,expected,diagnostic_probe=diagnostic_probe,execution_node=execution_node)
    owner=closed_actor(primary/'owned-job',actor(expected['owner_identity']),OWNER)
    native=closed_actor(primary/'native-gate/process',actor(expected['native_identity']),NATIVE)
    need(read(primary/'owner.json')==owner['result'],'original_complete_owner_closure')
    result=read(primary/'result.json');wrapper=read(primary/'wrapper-result.json');gate=read(primary/'native-gate/result.json')
    need(result.get('execution_node','AQUA3060')==execution_node,'actual_result_execution_node')
    result_kind='axone_P8_activity_archive_probe' if diagnostic_probe else 'axone_P8_activity_case'
    need(result['kind']==result_kind and result['schema_version']==1 and result['finished'] is True and
         result['first_claim_consumed'] is (not diagnostic_probe) and
         result['independent_Test_executed'] is result['full_P8_accepted'] is False and
         result['native_process']==native['result'] and result['gate']==gate,'original_closed_activity_result')
    # Original MINIPC producer722/723 records the two actual outcomes instead
    # of the AQUA wrapper's redundant dispatch flag. Both Jobs and the exact
    # first claim have already been independently checked above. Do not invent
    # or patch a field in a running producer's eventual receipt.
    dispatch_attested=(wrapper.get('actual_dispatch_performed') is True)
    if peer_wrapper:
        dispatch_attested=(wrapper['Native_executed'] is result['Native_executed'] is True and
                           wrapper['first_claim_consumed'] is result['first_claim_consumed'] is True)
    need(wrapper['finished'] is True and dispatch_attested and
         wrapper['case_id']==expected['case_id'] and wrapper['attempt_id']==expected['attempt_id'] and
         wrapper['result_record']['bytes']==record(primary/'result.json')['bytes'] and
         wrapper['result_record']['sha256']==record(primary/'result.json')['sha256'],'original_wrapper_result')
    context=primary/'execution-context';source=read(context/'source.json')
    need(source==expected['source'] and first['producer_root']==source['root_commit'] and
         first['producer_bin']==source['bin_commit'],'same_executed_source_and_claim')
    for row in source['files']:
        need(record(member(context,row['name']))=={k:row[k] for k in ('bytes','sha256')},'all_executed_source_bytes')
    runtime=read(primary/'runtime.json')
    from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity,digest_json
    need(runtime['runtime_fingerprint']==FP and runtime_content_identity(runtime)==runtime['runtime_identity'] and
         digest_json(runtime['runtime_identity'])==FP and native['request']['runtime']==runtime and
         native['identity']['runtime_fingerprint']==FP,'actual_same_runtime')
    origin=Path(expected['origin_primary'])
    native_id=PROBE_ID if diagnostic_probe else ID
    need(native['request']['arguments']==['--gtest_filter='+native_id,
         '--gtest_output=xml:'+str(origin/'native-gate/native.xml'),
         '--timelearner-capture-directory',str(origin/'native-gate/process')],
         'one_original_native_body_and_capture_directory')
    assets=[runtime['executable'],runtime['app_ini'],*runtime['resolved_libraries'],*runtime['runtime_auxiliary_files'].values()]
    need(len(assets)==len({Path(r['path']).name.casefold() for r in assets})==20,'all20_distinct_runtime_assets')
    for row in assets:
        need(record(primary/'retained-runtime'/Path(row['path']).name)==dict(bytes=row['size'],sha256=row['sha256']),
             'retained_runtime_asset')
    from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
    xml=primary/'native-gate/native.xml'
    if xml.exists():
        need(audit_junit(xml,[native_id],full_names=True)==gate['inventory'],'one_exact_test_inventory')
    else:
        # Only the two pinned 698/699 timeouts. Never infer a passed test from partial data.
        p=native['result']
        need(not diagnostic_probe and execution_node=='AQUA3060' and
             record(primary/'activity-binding.json')['sha256']=='190b73ea1c281c034233c881d1edcaddcf1bccb5db5da442ceb6a170a8b5a582'
             and result['Native_executed'] is True and result['complete'] is wrapper['complete'] is False
             and gate['execution']==p['execution']=='timeout' and p['returncode']==1460
             and p['validity']=='provenance_missing' and p['runtime_provenance']=='not_captured'
             and p['cooperative_capture']=='not_ready' and gate['validity']=='incomplete_test_observation'
             and gate['assertion_status']=='not_assessed' and gate['inventory'] is gate['scientific_verdict'] is None
             and owner['result']['returncode']==1 and owner['result']['execution']=='process_error'
             and not native['natural_success'] and not owner['natural_success'],'exact_closed_partial_timeout_only')
    captured=(native['result']['cooperative_capture']=='completed' and
              native['result']['runtime_provenance']=='loaded_files_captured')
    if captured:
        process=primary/'native-gate/process';ready=dict(kind='native_runtime_capture_ready',schema_version=2,
            pid=expected['native_identity']['pid'],creation_filetime=expected['native_identity']['creation_filetime'])
        need(read(process/'capture-ready.json')==ready and
             read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),'late_actual_capture_handshake')
        mappings=read(process/'loaded-files.json')
        need(0<len(mappings)<=128 and len(mappings)==native['result']['observed_module_files'] and
             runtime['executable'] in mappings,'actual_observed_module_list')
        boundary=read(process/'boundary-loaded-files.json')
        need(runtime['executable'] in boundary and all(row in mappings for row in boundary),
             'actual_cooperative_boundary_is_preserved_in_observed_modules')
        private={Path(row['path']).name.casefold():row for row in
                 [runtime['executable'],*runtime['resolved_libraries'],
                  *[r for r in runtime['runtime_auxiliary_files'].values() if Path(r['path']).suffix.lower()=='.dll']]}
        private_directory=Path(runtime['executable']['path']).parent
        for row in mappings:
            name=Path(row['path']).name.casefold()
            if name in private:need(row==private[name],'observed_private_module_exact_path_and_bytes')
            if Path(row['path']).parent==private_directory:
                need(name in private,'no_undeclared_private_module')
    eligible=(result['complete'] is True and wrapper['complete'] is True and owner['natural_success'] is True and
              captured and gate['validity']=='valid' and gate['assertion_status']=='passed')
    return dict(role='native',process_closure='bound_windows_job_closed',complete=result['complete'],
        execution_scope='P8_activity_archive_probe' if diagnostic_probe else 'P8_activity_TrainCal',
        execution_node=execution_node,models_executed=not diagnostic_probe,Native_executed=True,
        validity=gate['validity'],assertion_status=gate['assertion_status'],actual_runtime_capture_complete=captured,
        full_numeric_TrainCal_reading_eligible=eligible and not diagnostic_probe,
        diagnostic_probe_capture_verified=eligible if diagnostic_probe else False,
        scientific_reading_complete=False,full_P8_accepted=False,
        automatic_native_retry_allowed=False,scientific_verdict=None)
