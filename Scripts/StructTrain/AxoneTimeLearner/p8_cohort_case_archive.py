"""Per-case archival contract for the ten actual600/601 executions.

An independent case may close while its model-free cohort parent is alive.
Only the scientific child's complete Job closure establishes process closure.
The immutable startup binding preserves every original actor and config. This
module neither executes a model nor certifies Train/Cal/Test data semantics.
"""
from pathlib import Path
from p8_peer_closed_transport import read,record,closed_actor,inventory

GIB=1024**3
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
BINDING_RECORD=dict(bytes=309602,sha256='94166561bc24cfe49f9bea41728b7fd4d7de5ce93526391dd7aac32e9c9d04cc')
OWNER_LIMITS=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800)
NATIVE_LIMITS=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000)


def need(value,reason):
    if not value:raise ValueError('p8_cohort_case_archive_'+reason)


def bindings(path):
    need(record(path)==BINDING_RECORD,'exact_published_600601_execution_binding_bytes')
    value=read(path)
    need(value['kind']=='axone_P8_cohort600601_execution_bindings' and value['schema_version']==1 and
        len(value['cases'])==10 and set(value['nodes'])=={'AQUA3060','MINIPC'} and
        value['models_executed'] is value['new_claims_created'] is value['new_reservations_created'] is False,
        'binding_scope_is_metadata_not_scientific_completion')
    return value


def actor_expected(value):
    return dict(pid=value['pid'],creation_filetime=value['creation_filetime'],job=value['job_name'])


def member(root,name):
    relative=Path(name)
    need(not relative.is_absolute() and not relative.drive and '..' not in relative.parts,'relative_member_only')
    path=Path(root)/relative
    need(path.resolve(strict=True).is_relative_to(Path(root).resolve(strict=True)),'contained_member')
    return path


def exact_ref(root,origin,value,name):
    need(Path(value['path'])==Path(origin)/name and record(member(root,name))==
        {k:value[k] for k in ('bytes','sha256')},'exact_original_reference_'+name.replace('/','_'))


def claim_scope(primary,expected,node,first=None):
    """The original live observation is historical; it does not prove exit."""
    primary=Path(primary);origin=Path(expected['origin_primary'])
    first=read(primary/'first-native-claim.json') if first is None else first
    need(first['kind']=='axone_P8_private_TrainCal_first_physical_claim' and first['schema_version']==2 and
        first['case_id']==expected['case_id'] and first['attempt_id']==expected['attempt_id'] and
        first['producer_root']==expected['source_root'] and first['producer_bin']==expected['source_bin'] and
        first['physical_execution_sha256']==expected['physical_execution_sha256'] and
        first['execution_node']==expected['execution_node'] and first['runtime_fingerprint']==FP and
        first['automatic_native_retry_allowed'] is first['independent_Test_available_to_training'] is first['full_P8_accepted'] is False,
        'one_actual_original_physical_claim')
    observation=first['original_coordinator'];identity=observation['identity'];wanted=expected['owner_identity']
    need(identity['pid']==wanted['pid'] and identity['creation_filetime']==wanted['creation_filetime'] and
        identity['job_name']==wanted['job_name'] and observation['actual_named_Job_membership'] is True and
        observation['current_kernel_identity']['creation_filetime']==wanted['creation_filetime'] and
        Path(observation['current_kernel_identity']['executable'])==Path(identity['executable']) and
        observation['models_executed_by_this_function'] is observation['process_created_or_stopped_by_this_function'] is False,
        'original_child_kernel_identity_and_membership')
    limits=observation['kernel_limits']
    need(limits['flags']==8712 and limits['memory_bytes']==8*GIB and limits['maximum_processes']==32 and
        0<=limits['peak_job_memory_bytes']<=8*GIB,'original_child_kernel_limits')
    for value,name in ((observation['request'],'owned-job/request.json'),
        (observation['identity_record'],'owned-job/owned-process.json'),
        (first['original_gate_specification'],'gate-specification.json')):exact_ref(primary,origin,value,name)
    a=expected['admission']
    need(first['capacity_admission']==a['central_capacity_admission'] and first['exact_Git_configuration']==a['runtime_case'],
        'original597_capacity_and_configuration')
    aggregate=first['aggregate_cohort_binding'];launch=read(primary/'case-launch.json')
    need(aggregate==launch['aggregate_binding'] and Path(aggregate['path'])==Path(node['parent_origin'])/'aggregate-preflight.json' and
        {k:aggregate[k] for k in ('bytes','sha256')}==node['parent_files']['aggregate-preflight.json'],
        'original_aggregate_binding_not_fabricated_parent_closure')
    return first


def frozen_context(primary,expected,node):
    for name,value in expected['frozen_records'].items():need(record(member(primary,name))==value,'immutable_startup_file_'+name)
    context=primary/'execution-context';source=read(context/'source.json')
    need(source==node['source'] and source['root_commit']==expected['source_root'] and
        source['bin_commit']==expected['source_bin'] and len(source['files'])==12,'same_actual_execution_source_descriptor')
    for row in source['files']:need(record(member(context,row['name']))=={k:row[k] for k in ('bytes','sha256')},'every_execution_source_byte')
    for name,value in node['source_context_records'].items():need(record(member(context,name))==value,'original_source_metadata_'+name)
    for name,value in node['parent_files'].items():need(record(member(primary/'cohort-evidence',name))==value,'original_aggregate_metadata_'+name)
    aggregate=read(primary/'cohort-evidence/aggregate-preflight.json')['current_owned_aggregate']
    need(aggregate==node['aggregate_original_observation'] and
        aggregate['identity']['pid']==node['parent_identity']['pid'] and
        aggregate['identity']['creation_filetime']==node['parent_identity']['creation_filetime'] and
        aggregate['kernel_limits']['flags']==8712 and aggregate['kernel_limits']['memory_bytes']==12*GIB and
        aggregate['kernel_limits']['maximum_processes']==64 and aggregate['actual_named_Job_membership'] is True,
        'actual_aggregate_budget_before_scientific_children')
    return source


def publication_scope(primary,publication,expected):
    # Authority comes from the independently Git-validated consumer packet,
    # never from an allow-list supplied by the archive being checked. A later
    # reader lists the accepted publisher commits in its own protocol.
    own=Path(__file__).parent;consumer_source=read(own/'source.json');consumer_policy=read(own/'protocol.json')
    allowed=consumer_policy.get('allowed_publication_roots',[consumer_source['root_commit']])
    need(publication['producer_root'] in allowed,'trusted_consumer_publication_root_authority')
    context=primary/'publication-context';source=read(context/'source.json');policy=read(context/'protocol.json')
    need(source['root_commit']==publication['producer_root'] and source['bin_commit']==publication['producer_bin'] and
        policy['kind']=='axone_P8_cohort_case_publisher' and policy['node']==expected['execution_node'] and
        policy['Native_allowed'] is policy['models_allowed'] is policy['new_claims_allowed'] is policy['new_tickets_allowed'] is False,
        'one_declared_model_free_publisher_source')
    for row in source['files']:need(record(member(context,row['name']))=={k:row[k] for k in ('bytes','sha256')},'every_publisher_source_byte')
    observation=publication['publisher_original_current_observation'];identity=read(context/'publisher-job/owned-process.json')
    request=read(context/'publisher-job/request.json');kernel=observation['kernel_limits']
    need(observation['identity']==identity and observation['current_kernel_identity']['creation_filetime']==identity['creation_filetime'] and
        observation['actual_named_Job_membership'] is True and kernel['flags']==8712 and kernel['memory_bytes']==2*GIB and
        kernel['maximum_processes']==16 and request['job_name']==identity['job_name'] and
        request['arguments']==['--worker'] and request['memory_bytes']==2*GIB and request['maximum_processes']==16 and
        request['maximum_wall_seconds']==policy['limits']['maximum_wall_seconds'],'actual_publisher_at_copy_not_a_fabricated_exit')
    for value,name in ((observation['request'],'request.json'),(observation['identity_record'],'owned-process.json')):
        need(record(context/'publisher-job'/name)=={k:value[k] for k in ('bytes','sha256')},'original_publisher_registration_bytes')
    entry=source['entry_record'];need(request['entry']==dict(path=entry['path'],size=entry['bytes'],sha256=entry['sha256']),
        'actual_declared_publisher_entry')


def capture(primary,expected,native,document):
    from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
    origin=Path(expected['origin_primary']);manifest=read(primary/'runtime.json');specification=read(primary/'gate-specification.json')
    need(manifest['runtime_fingerprint']==FP and runtime_content_identity(manifest)==manifest['runtime_identity'] and
        digest_json(manifest['runtime_identity'])==FP and native['request']['runtime']==manifest,'same_original_scientific_runtime')
    rows=[manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries'],*manifest['runtime_auxiliary_files'].values()]
    need(len(rows)==len({Path(r['path']).name.casefold() for r in rows})==20,'exact_twenty_retained_runtime_assets')
    for row in rows:need(record(primary/'retained-runtime'/Path(row['path']).name)==dict(bytes=row['size'],sha256=row['sha256']),
        'every_actual_retained_runtime_asset')
    need(specification['kind']=='timelearner_native_test_gate' and specification['schema_version']==8 and
        specification['expected_test_ids']==[ID] and specification['maximum_wall_seconds']==108000 and
        specification['process_limits']==dict(memory_bytes=6*GIB,maximum_processes=16) and
        specification['cooperative_runtime_capture'] is True and specification['artifact_directories']=={} and
        Path(specification['worker_lock'])==origin/'native-worker.lock' and
        Path(specification['runtime_manifest'])==origin/'runtime.json','exact_private_scientific_gate')
    need(native['request']['arguments']==['--gtest_filter='+ID,'--gtest_output=xml:'+str(origin/'native-gate/native.xml'),
        '--timelearner-capture-directory',str(origin/'native-gate/process')],'one_actual_native_body_and_capture_role')
    first=read(primary/'first-native-claim.json');need(first['data_inputs']==specification['data_inputs'] and len(first['data_inputs'])==2,
        'one_unchanged_two_input_claim')
    data={r['name']:r for r in specification['data_inputs']}
    expected_inputs={'P8_private_train_cal_case':('inputs/runtime-case.json',expected['admission']['runtime_case']),
        'P8_receiver_reference':('inputs/receiver-reference.json',expected['admission']['receiver_reference'])}
    need(set(data)==set(expected_inputs),'only_original_case_and_generator_reference')
    for name,(relative,value) in expected_inputs.items():
        row=data[name];exact_ref(primary,origin,row,relative)
        need({k:row[k] for k in ('bytes','sha256')}=={k:value[k] for k in ('bytes','sha256')} and
            record(primary/'native-gate/native-inputs'/name)=={k:value[k] for k in ('bytes','sha256')},'exact_original_and_staged_data')
    before,after=[read(primary/'native-gate'/n) for n in ('data-inputs-before.json','data-inputs-after.json')]
    need(before==after and before['source_bytes_unchanged'] is before['staged_bytes_unchanged'] is True,'unchanged_input_capture')
    process=primary/'native-gate/process';identity=native['identity']
    ready=dict(kind='native_runtime_capture_ready',schema_version=2,pid=identity['pid'],creation_filetime=identity['creation_filetime'])
    need(read(process/'capture-ready.json')==ready and read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),
        'actual_kernel_bound_late_capture')
    mappings=read(process/'loaded-files.json');boundary=read(process/'boundary-loaded-files.json')
    need(type(mappings) is list and type(boundary) is list and read(process/'partial-loaded-files.json')==mappings and
        len(mappings)==native['result']['observed_module_files'] and 1<=len(boundary)<=len(mappings)<=128 and
        all(r in mappings for r in boundary),'complete_original_loaded_module_roster')
    module_reading=read(primary/'origin-module-reading.json')
    need(module_reading['complete'] is module_reading['all_origin_module_bytes_match'] is True and
        module_reading['files']==mappings and module_reading['models_executed'] is False,
        'actual_origin_byte_check_not_cross_host_PID_inference')
    declared={Path(v['path']).name.casefold():v for v in [manifest['executable'],*manifest['resolved_libraries']]}
    for row in mappings:
        key=Path(row['path']).name.casefold()
        if key in declared:need(Path(row['path'])==Path(declared[key]['path']) and
            all(row[k]==declared[key][k] for k in ('size','sha256')),'original_loaded_declared_code')
    need(any(Path(r['path'])==Path(manifest['executable']['path']) and
        all(r[k]==manifest['executable'][k] for k in ('size','sha256')) for r in boundary),
        'original_executable_at_late_capture_boundary')
    gate=read(primary/'native-gate/result.json')
    need(gate==document['gate'] and document['native_process']==native['result'] and
        audit_junit(primary/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'exact_original_JUnit_inventory')
    need(native['natural_success'] is native['reported_peak_within_budget'] is True and native['result']['cooperative_capture']=='completed' and
        native['result']['runtime_provenance']=='loaded_files_captured' and gate['assertion_status']=='passed' and
        document['complete'] is document['native_checks_passed'] is True,'complete_passing_capture_not_training_success')
    export=read(primary/'native-gate/native/P8ScientificTrainCal/export-manifest.json')
    need(export['kind']=='axone_p8_actual_post_Cal_export' and export['case_id']==expected['case_id'],'actual_finished_TrainCal_export')
    guard=document['resource_report']
    need(guard['stop_requested'] is guard['process_termination_performed_by_this_guard'] is False,'no_resource_stopped_positive_capture')
    return True


def terminal(attempt,*,binding_path=None,publication=None):
    primary=Path(attempt);binding=bindings(primary/'cohort-binding.json' if binding_path is None else binding_path)
    need(primary.name in binding['cases'],'one_of_the_ten_declared_attempts')
    expected=binding['cases'][primary.name];node=binding['nodes'][expected['execution_node']]
    document=read(primary/'result.json');marker=read(primary/'closed-controller.json')
    need(document['kind']=='axone_P8_local_cohort_case' and document['schema_version']==1 and document['finished'] is True and
        document['case_id']==expected['case_id'] and document['attempt_id']==expected['attempt_id'] and
        document['producer_root']==expected['source_root'] and document['producer_bin']==expected['source_bin'] and
        document['physical_execution_sha256']==expected['physical_execution_sha256'] and
        document['first_claim_consumed'] is True and document['independent_Test_executed'] is document['full_P8_accepted'] is False,
        'actual_terminal_scientific_child_scope')
    owner=closed_actor(primary/'owned-job',actor_expected(expected['owner_identity']),OWNER_LIMITS)
    need(owner['result']==read(primary/'owner.json')==marker['actual_closed_owner'] and marker['complete'] is True and
        marker['producer_root']==expected['source_root'] and marker['producer_bin']==expected['source_bin'] and
        marker['case_complete']==document['complete'] and marker['Native_replayed'] is marker['scientific_reading_complete'] is False,
        'whole_scientific_child_job_closed_not_whole_parent_inferred')
    exact_ref(primary,expected['origin_primary'],marker['case_result'],'result.json')
    frozen_context(primary,expected,node);claim_scope(primary,expected,node)
    durable=publication is None
    if durable:publication=read(primary/'case-publication.json')
    else:need(not (primary/'case-publication.json').exists(),'candidate_checked_before_durable_publication')
    need(publication['complete'] is True and publication['original_primary']==expected['origin_primary'] and
        publication['case_id']==expected['case_id'] and publication['attempt_id']==expected['attempt_id'] and
        publication['Native_executed'] is publication['new_claims_created'] is publication['new_reservations_created'] is False and
        publication['scientific_completion_attested'] is False,'per_case_copy_receipt_not_scientific_acceptance')
    publication_scope(primary,publication,expected)
    need(1<=len(publication['files'])<=50000 and sum(v['bytes'] for v in publication['files'].values())==publication['total_bytes']<=8*GIB,
        'complete_bounded_published_inventory')
    actual,total=inventory(primary,8*GIB,50000)
    if durable:actual.pop('case-publication.json')
    need(actual==publication['files'],'every_published_byte_and_no_unlisted_member')
    native=None;issues=[];positive=False
    try:
        native=closed_actor(primary/'native-gate/process',actor_expected(expected['native_identity']),NATIVE_LIMITS)
        positive=capture(primary,expected,native,document) and owner['natural_success'] and owner['reported_peak_within_budget']
    except Exception as error:issues.append(dict(type=type(error).__name__,reason=str(error)))
    return dict(role='native',process_closure='bound_windows_job_closed',execution_node=expected['execution_node'],
        execution_scope='P8_first_local_hetero_cohort_TrainCal',complete=document['complete'],
        native_checks_passed=document.get('native_checks_passed',False),reported_models_executed=document.get('Native_executed',False),
        positive_closed_Native_evidence_complete=bool(positive),provenance_issues=issues,
        publication_record_durable=durable,original_native_startup_proven=True,
        aggregate_parent_terminal_required_for_independent_case=False,original_scientific_owner_closed=True,
        independent_TrainCal_data_semantics_read=False,independent_Test_performed=False,full_P8_accepted=False,scientific_verdict=None)
