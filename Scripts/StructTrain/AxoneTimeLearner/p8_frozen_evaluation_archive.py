"""Closed-archive contract for the two actual frozen Evaluations616/619.

Ownership, source, frozen inputs and complete capture are distinct from an
independent scientific read. A case may close while its queue parent lives.
"""
from pathlib import Path
import copy
from p8_peer_closed_transport import read,record,closed_actor,inventory
from p8_cohort_case_archive import actor_expected,member,exact_ref

GIB=1024**3
CLAIM_REALM='P8PostCalEvaluation'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificEvaluation.ImportsFrozenModelAndCapturesDeclaredPhases'
BINDING_RECORD=dict(bytes=45380,sha256='ed3ab27960244daed9d4ef0e7c28722a335e2da943dcc3b42c5cd85eefeda98c')
OWNER_LIMITS=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=170400)
NATIVE_LIMITS=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=159600)


def need(condition,reason):
    if not condition:raise ValueError('p8_frozen_archive_'+reason)


def selected_authority():
    """Consumer policy is Git-authenticated by its contained entry, not by an archive."""
    policy=Path(__file__).with_name('protocol.json')
    return read(policy,65536).get('selected_frozen_binding') if policy.is_file() else None


def selected_bindings(path,authority):
    """One actual616 child; the trusted record must be supplied outside the payload."""
    need(authority['kind']=='axone_P8_single_started_frozen_binding_authority' and authority['schema_version']==1 and
        authority['span_ms'] in (50,200),'declared_single_case_authority')
    expected_record=authority['binding_record']
    need(type(expected_record['bytes']) is int and 0<expected_record['bytes']<=1024**2 and
        type(expected_record['sha256']) is str and len(expected_record['sha256'])==64 and
        set(expected_record['sha256'])<=set('0123456789abcdef') and record(path)==expected_record,'exact_independently_admitted_single_binding')
    value=read(path);span=authority['span_ms'];attempt=f'p8-evaluation613-n15-span{span}-r01-seq-01'
    need(value['kind']=='axone_P8_frozen_Evaluation_execution_bindings' and value['schema_version']==1 and
        set(value['cases'])=={attempt} and set(value['nodes'])=={'AQUA3060'} and
        value['models_executed'] is value['new_claims_created'] is value['new_reservations_created'] is
        value['scientific_completion_attested'] is False and
        value['outstanding_unstarted_spans_ms']==([100,200] if span==50 else []),'one_started_case_only')
    case=value['cases'][attempt];node=value['nodes']['AQUA3060']
    need(case['attempt_id']==attempt and case['case_id']==f'p8eval_span{span}_r01_same_o7_uniform_managed_seq' and
        case['span_ms']==span and case['execution_node']=='AQUA3060' and
        case['source_root']=='4bf44566c4493cc559008257509cf756b4bd5b0f' and
        case['source_bin']=='83fdd809c15c807cdd1a0b4332d27e77a9f004d5' and
        case['admission_Git_record']==authority['admission_record'] and
        node['source']['root_commit']==case['source_root'] and node['source']['bin_commit']==case['source_bin'] and
        Path(node['parent_origin'])==Path(r'C:\Projects\nmsdk-axone-control\p8-peer616-aqua3060-01'),
        'specific_original_queue_and_frozen_admission')
    need(Path(case['origin_primary'])==Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Cohorts\p8-frozen-evaluation613-aqua3060-01')/attempt and
        case['native_identity']['runtime_fingerprint']==FP and
        all(type(case[k]['pid']) is int and case[k]['pid']>0 and
            type(case[k]['creation_filetime']) is str and case[k]['creation_filetime'].isdigit() and
            case[k]['job_name'].startswith('Local\\') for k in ('owner_identity','native_identity')),
        'actual_started_child_not_an_unstarted_declaration')
    return value


def bindings(path,*,authority=None):
    authority=selected_authority() if authority is None else authority
    if authority is not None:return selected_bindings(path,authority)
    need(record(path)==BINDING_RECORD,'exact_published620_binding')
    value=read(path)
    need(value['kind']=='axone_P8_frozen_Evaluation_execution_bindings' and value['schema_version']==1 and
        len(value['cases'])==2 and set(value['nodes'])=={'AQUA3060','MINIPC'} and
        value['models_executed'] is value['new_claims_created'] is value['new_reservations_created'] is
        value['scientific_completion_attested'] is False and value['outstanding_unstarted_spans_ms']==[200],
        'two_started_cases_only_not_full_P8')
    return value


def claim_scope(primary,expected,node,first=None):
    primary=Path(primary);origin=Path(expected['origin_primary'])
    first=read(primary/'first-native-claim.json') if first is None else first
    need(first['kind']=='axone_P8_frozen_Evaluation_first_physical_claim' and first['schema_version']==2 and
        first['case_id']==expected['case_id'] and first['attempt_id']==expected['attempt_id'] and
        first['producer_root']==expected['source_root'] and first['producer_bin']==expected['source_bin'] and
        first['physical_execution_sha256']==expected['physical_execution_sha256'] and
        first['execution_node']==expected['execution_node'] and first['runtime_fingerprint']==FP and
        first['Train_allowed'] is first['Cal_allowed'] is first['automatic_native_retry_allowed'] is first['full_P8_accepted'] is False,
        'one_actual_frozen_Evaluation_claim')
    observed=first['original_coordinator'];identity=observed['identity'];wanted=expected['owner_identity'];limits=observed['kernel_limits']
    need(identity==wanted and observed['current_kernel_identity']['creation_filetime']==wanted['creation_filetime'] and
        Path(observed['current_kernel_identity']['executable'])==Path(identity['executable']) and
        observed['actual_named_Job_membership'] is True and limits['flags']==8712 and limits['memory_bytes']==8*GIB and
        limits['maximum_processes']==32 and 0<=limits['peak_job_memory_bytes']<=8*GIB,'original_case_kernel_ownership')
    for value,name in ((observed['request'],'owned-job/request.json'),(observed['identity_record'],'owned-job/owned-process.json'),
        (first['original_gate_specification'],'gate-specification.json'),(first['exact_admission'],'accepted-admission.json')):
        exact_ref(primary,origin,value,name)
    a=expected['admission']
    need(first['capacity_admission']==a['central_capacity_admission'] and first['original_parent_inputs']==a['data_inputs'] and
        first['accepted_parent_scope']==a['accepted_parent_scope'] and read(primary/'accepted-admission.json')==a,
        'original613_ticket_and_accepted_frozen_parent')
    aggregate=first['aggregate_cohort_binding'];launch=read(primary/'case-launch.json')
    need(aggregate==launch['aggregate_binding'] and Path(aggregate['path'])==Path(node['parent_origin'])/'aggregate-preflight.json' and
        {k:aggregate[k] for k in ('bytes','sha256')}==node['parent_files']['aggregate-preflight.json'],'original_queue_not_inferred_exit')
    return first


def frozen_context(primary,expected,node):
    for name,value in expected['frozen_records'].items():need(record(member(primary,name))==value,'immutable_startup_'+name)
    context=primary/'execution-context';source=read(context/'source.json')
    need(source==node['source'] and source['root_commit']==expected['source_root'] and
        source['bin_commit']==expected['source_bin'] and len(source['files'])==14,'same_actual_execution_source')
    for row in source['files']:need(record(member(context,row['name']))=={k:row[k] for k in ('bytes','sha256')},'every_execution_source_byte')
    for name,value in node['source_context_records'].items():need(record(member(context,name))==value,'original_source_metadata_'+name)
    for name,value in node['parent_files'].items():need(record(member(primary/'cohort-evidence',name))==value,'original_queue_metadata_'+name)
    aggregate=read(primary/'cohort-evidence/aggregate-preflight.json')['current_owned_aggregate']
    need(aggregate==node['aggregate_original_observation'] and aggregate['identity']==node['parent_identity'] and
        aggregate['actual_named_Job_membership'] is True and aggregate['kernel_limits']['flags']==8712 and
        aggregate['kernel_limits']['memory_bytes']==8*GIB and aggregate['kernel_limits']['maximum_processes']==64,
        'original_8GiB_aggregate_before_children')


def publication_scope(primary,publication,expected):
    own=Path(__file__).parent;source=read(own/'source.json');policy=read(own/'protocol.json')
    allowed=policy.get('allowed_publication_roots',[source['root_commit']])
    need(publication['producer_root'] in allowed,'independently_trusted_consumer_publisher_authority')
    context=primary/'publication-context';publisher=read(context/'source.json');p=read(context/'protocol.json')
    need(publisher['root_commit']==publication['producer_root'] and publisher['bin_commit']==publication['producer_bin'] and
        p['kind']=='axone_P8_frozen_Evaluation_case_publisher' and p['node']==expected['execution_node'] and
        p['Native_allowed'] is p['models_allowed'] is p['new_claims_allowed'] is p['new_tickets_allowed'] is False,
        'separate_model_free_publisher_role')
    for row in publisher['files']:need(record(member(context,row['name']))=={k:row[k] for k in ('bytes','sha256')},'every_publisher_source_byte')
    observed=publication['publisher_original_current_observation'];identity=read(context/'publisher-job/owned-process.json')
    request=read(context/'publisher-job/request.json');limits=observed['kernel_limits'];entry=publisher['entry_record']
    need(observed['identity']==identity and observed['current_kernel_identity']['creation_filetime']==identity['creation_filetime'] and
        observed['actual_named_Job_membership'] is True and limits['flags']==8712 and limits['memory_bytes']==2*GIB and
        limits['maximum_processes']==16 and request['job_name']==identity['job_name'] and request['arguments']==['--worker'] and
        request['memory_bytes']==2*GIB and request['maximum_processes']==16 and request['maximum_wall_seconds']==p['limits']['maximum_wall_seconds'] and
        request['entry']==dict(path=entry['path'],size=entry['bytes'],sha256=entry['sha256']),'actual_publisher_owner_not_fabricated_exit')
    for ref,name in ((observed['request'],'request.json'),(observed['identity_record'],'owned-process.json')):
        need(record(context/'publisher-job'/name)=={k:ref[k] for k in ('bytes','sha256')},'original_publisher_registration')


def capture(primary,expected,native,document):
    from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
    origin=Path(expected['origin_primary']);manifest=read(primary/'runtime.json');spec=read(primary/'gate-specification.json')
    need(manifest['runtime_fingerprint']==FP and runtime_content_identity(manifest)==manifest['runtime_identity'] and
        digest_json(manifest['runtime_identity'])==FP and native['request']['runtime']==manifest,'same_original_scientific_runtime')
    assets=[manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries'],*manifest['runtime_auxiliary_files'].values()]
    need(len(assets)==len({Path(r['path']).name.casefold() for r in assets})==20,'twenty_original_runtime_assets')
    for row in assets:need(record(primary/'retained-runtime'/Path(row['path']).name)==dict(bytes=row['size'],sha256=row['sha256']),
        'every_retained_runtime_byte')
    need(spec['kind']=='timelearner_native_test_gate' and spec['schema_version']==8 and spec['expected_test_ids']==[ID] and
        spec['maximum_wall_seconds']==159600 and spec['process_limits']==dict(memory_bytes=6*GIB,maximum_processes=16) and
        spec['cooperative_runtime_capture'] is True and spec['artifact_directories']=={} and
        Path(spec['worker_lock'])==origin/'native-worker.lock' and Path(spec['runtime_manifest'])==origin/'runtime.json',
        'exact_frozen_Evaluation_gate')
    need(native['request']['arguments']==['--gtest_filter='+ID,'--gtest_output=xml:'+str(origin/'native-gate/native.xml'),
        '--timelearner-capture-directory',str(origin/'native-gate/process')],'one_actual_Evaluation_body')
    first=read(primary/'first-native-claim.json');need(first['data_inputs']==spec['data_inputs'] and len(first['data_inputs'])==5,'five_original_inputs')
    data={r['name']:r for r in first['data_inputs']};wanted={r['name']:r for r in expected['admission']['data_inputs']}
    need(set(data)==set(wanted) and len(data)==5,'complete_frozen_input_roster')
    for name,value in wanted.items():
        row=data[name];exact_ref(primary,origin,row,'inputs/'+name)
        need({k:row[k] for k in ('bytes','sha256')}=={k:value[k] for k in ('bytes','sha256')} and
            record(primary/'native-gate/native-inputs'/name)=={k:value[k] for k in ('bytes','sha256')},'original_and_staged_frozen_bytes')
    before,after=[read(primary/'native-gate'/name) for name in ('data-inputs-before.json','data-inputs-after.json')]
    need(before==after and before['source_bytes_unchanged'] is before['staged_bytes_unchanged'] is True,'unchanged_input_capture')
    process=primary/'native-gate/process';identity=native['identity']
    ready=dict(kind='native_runtime_capture_ready',schema_version=2,pid=identity['pid'],creation_filetime=identity['creation_filetime'])
    need(read(process/'capture-ready.json')==ready and read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),
        'kernel_bound_late_capture_handshake')
    mappings=read(process/'loaded-files.json');boundary=read(process/'boundary-loaded-files.json')
    need(type(mappings) is list and type(boundary) is list and read(process/'partial-loaded-files.json')==mappings and
        len(mappings)==native['result']['observed_module_files'] and 1<=len(boundary)<=len(mappings)<=128 and
        all(r in mappings for r in boundary),'complete_original_loaded_module_roster')
    origin_check=read(primary/'origin-module-reading.json')
    need(origin_check['complete'] is origin_check['all_origin_module_bytes_match'] is True and origin_check['files']==mappings and
        origin_check['models_executed'] is False,'actual_origin_module_bytes_not_remote_PID_inference')
    declared={Path(v['path']).name.casefold():v for v in [manifest['executable'],*manifest['resolved_libraries']]}
    for row in mappings:
        key=Path(row['path']).name.casefold()
        if key in declared:need(Path(row['path'])==Path(declared[key]['path']) and
            all(row[k]==declared[key][k] for k in ('size','sha256')),'actual_loaded_declared_code')
    need(any(Path(r['path'])==Path(manifest['executable']['path']) and
        all(r[k]==manifest['executable'][k] for k in ('size','sha256')) for r in boundary),'executable_at_capture_boundary')
    gate=read(primary/'native-gate/result.json')
    need(gate==document['gate'] and document['native_process']==native['result'] and
        audit_junit(primary/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_exact_JUnit_inventory')
    need(native['natural_success'] is native['reported_peak_within_budget'] is True and native['result']['cooperative_capture']=='completed' and
        native['result']['runtime_provenance']=='loaded_files_captured' and gate['assertion_status']=='passed' and
        document['complete'] is document['native_checks_passed'] is True,'complete_capture_not_classification_success')
    summary=read(primary/'native-gate/native/P8ScientificEvaluation/study.json')
    need(summary['kind']=='axone_p8_post_Cal_evaluation_run' and summary['complete'] is True and
        summary['case_id']==expected['admission']['original_case_id'] and summary['windows']==266 and summary['fresh_imports']==2,
        'complete_Evaluation_phases_not_TrainCal_export')
    need(document['resource_report']['stop_requested'] is document['resource_report']['process_termination_performed_by_this_guard'] is False,
        'not_a_resource_stopped_positive_capture')
    return True


def terminal(attempt,*,binding_path=None,publication=None,binding_authority=None):
    primary=Path(attempt);binding=bindings(primary/'cohort-binding.json' if binding_path is None else binding_path,authority=binding_authority)
    need(primary.name in binding['cases'],'one_of_two_actually_started_Evaluations')
    expected=binding['cases'][primary.name];node=binding['nodes'][expected['execution_node']]
    document=read(primary/'result.json');marker=read(primary/'closed-controller.json')
    need(document['kind']=='axone_P8_frozen_Evaluation_case' and document['schema_version']==1 and document['finished'] is True and
        document['case_id']==expected['case_id'] and document['attempt_id']==expected['attempt_id'] and
        document['producer_root']==expected['source_root'] and document['producer_bin']==expected['source_bin'] and
        document['physical_execution_sha256']==expected['physical_execution_sha256'] and document['first_claim_consumed'] is True and
        document['Train_executed'] is document['Cal_executed'] is document['full_P8_accepted'] is False,'actual_terminal_Evaluation_scope')
    owner=closed_actor(primary/'owned-job',actor_expected(expected['owner_identity']),OWNER_LIMITS)
    need(owner['result']==read(primary/'owner.json')==marker['actual_closed_owner'] and marker['complete'] is True and
        marker['producer_root']==expected['source_root'] and marker['producer_bin']==expected['source_bin'] and
        marker['Native_replayed'] is marker['scientific_reading_complete'] is False and marker['original_primary']==expected['origin_primary'],
        'whole_scientific_child_closed_without_inferred_queue_exit')
    exact_ref(primary,expected['origin_primary'],marker['case_result'],'result.json')
    frozen_context(primary,expected,node);claim_scope(primary,expected,node)
    durable=publication is None
    if durable:publication=read(primary/'case-publication.json')
    else:need(not (primary/'case-publication.json').exists(),'candidate_checked_before_commit')
    need(publication['complete'] is True and publication['original_primary']==expected['origin_primary'] and
        publication['case_id']==expected['case_id'] and publication['attempt_id']==expected['attempt_id'] and
        publication['Native_executed'] is publication['new_claims_created'] is publication['new_reservations_created'] is
        publication['scientific_completion_attested'] is False,'copy_receipt_is_not_scientific_acceptance')
    publication_scope(primary,publication,expected)
    need(1<=len(publication['files'])<=50000 and sum(v['bytes'] for v in publication['files'].values())==publication['total_bytes']<=8*GIB,
        'bounded_complete_publication_inventory')
    actual,_=inventory(primary,8*GIB,50000)
    if durable:actual.pop('case-publication.json')
    need(actual==publication['files'],'every_published_byte_and_no_extra_member')
    positive=False;issues=[]
    try:
        native=closed_actor(primary/'native-gate/process',actor_expected(expected['native_identity']),NATIVE_LIMITS)
        positive=capture(primary,expected,native,document) and owner['natural_success'] and owner['reported_peak_within_budget']
    except Exception as error:issues.append(dict(type=type(error).__name__,reason=str(error)))
    return dict(role='native',process_closure='bound_windows_job_closed',execution_node=expected['execution_node'],
        execution_scope='P8_frozen_model_Evaluation',complete=document['complete'],native_checks_passed=document.get('native_checks_passed',False),
        reported_models_executed=document.get('Native_executed',False),positive_closed_Native_evidence_complete=bool(positive),provenance_issues=issues,
        publication_record_durable=durable,original_native_startup_proven=True,original_scientific_owner_closed=True,
        aggregate_parent_terminal_required_for_independent_case=False,independent_Evaluation_data_semantics_read=False,
        full_P8_accepted=False,scientific_verdict=None)


class SelectedContract:
    """Reuse all ownership/capture checks with one independently pinned binding.

    Existing620 default consumers retain their original two-case byte pin.
    A new publisher/reader passes a policy published before consuming its case.
    The sealer's separately loaded copy obtains that same policy by __file__.
    """
    OWNER_LIMITS=OWNER_LIMITS
    NATIVE_LIMITS=NATIVE_LIMITS
    CLAIM_REALM=CLAIM_REALM
    actor_expected=staticmethod(actor_expected)
    claim_scope=staticmethod(claim_scope)

    def __init__(self,authority):
        self.authority=copy.deepcopy(authority)
        self.BINDING_RECORD=copy.deepcopy(authority['binding_record'])

    def bindings(self,path):return bindings(path,authority=self.authority)

    def terminal(self,attempt,*,binding_path=None,publication=None):
        return terminal(attempt,binding_path=binding_path,publication=publication,binding_authority=self.authority)
