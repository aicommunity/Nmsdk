"""Closed standalone707 archive; older queue Evaluations keep their contract.

Reuses the qualified dense-capture provenance audit, not its queue ownership
schema. Negative closure remains archivable without numerical acceptance.
"""
from pathlib import Path
from p8_peer_closed_transport import read,record,ref,closed_actor,inventory
from p8_cohort_case_archive import exact_ref
from p8_frozen_evaluation_archive import capture,publication_scope

GIB=1024**3
BINDING_RECORD=dict(bytes=25791,sha256='42b0dfc00d71c0db9e49fdd2ff5951f13bfa49aec74fcce6daaa6c36c910e897')
SOURCE='b43baaef28baed536bd40d9fb7aa764a72a7832e'
OWNER_LIMITS=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=170400)
NATIVE_LIMITS=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=159600)
ATTEMPT='p8-evaluation705-n15-span480-r01-seq-01'
CASE='p8eval_span480_r01_same_o7_uniform_managed_seq'
KEY='b80e8011c93a9c3e8a2e3e0709b31c2d69cb1368eb1eb13540fd23749b9a369f'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'


def need(condition,reason):
    if not condition:raise ValueError('p8_frozen480_archive_'+reason)


def validate_binding(value):
    need(value['kind']=='axone_P8_frozen480_execution_binding' and value['schema_version']==1 and
        value['scientific_producer_root']==SOURCE and value['case']['attempt_id']==ATTEMPT and
        value['case']['case_id']==CASE and value['case']['physical_execution_sha256']==KEY and
        value['runtime_fingerprint']==value['case']['scientific_runtime_fingerprint']==FP and
        value['models_executed_by_binding'] is value['scientific_reading_attested'] is
        value['loaded_runtime_provenance_attested'] is False,'actual708_single_case_scope')
    actors=value['actors']
    need(len(actors)==2 and actors[0]['limits']==OWNER_LIMITS and actors[1]['limits']==NATIVE_LIMITS and
        actors[0]['expected']['pid']==14672 and actors[0]['expected']['creation_filetime']=='134415157859463237' and
        actors[0]['expected']['job']=='Local\\AxoneWorker-dff96d09-19fd-4de3-bd23-c870b2fe34aa' and
        actors[1]['expected']['pid']==8272 and actors[1]['expected']['creation_filetime']=='134415158206841301' and
        actors[1]['expected']['job']=='Local\\TimeLearner-aa758da9-d858-4ff5-8a82-2f0bffb7489a','original_actors_and_limits')
    for row in actors:
        observation=row['observation'];identity=observation['identity'];wanted=row['expected']
        need(observation['state']=='running' and observation['named_Job_membership'] is True and
            identity['pid']==wanted['pid'] and identity['creation_filetime']==wanted['creation_filetime'] and
            identity['job_name']==wanted['job'] and observation['kernel_limits']['flags']==8712 and
            observation['kernel_limits']['memory_bytes']==row['limits']['memory_bytes'] and
            observation['kernel_limits']['maximum_processes']==row['limits']['maximum_processes'],
            'bound_live_startup_is_not_inferred_from_receipts')
    need(len(value['frozen_startup_records'])==16 and len(value['actual_source_records'])==11 and
        value['actual_source_descriptor']['root_commit']==SOURCE,'complete_original_startup_source_roster')
    return value


def bindings(path):
    need(record(path)==BINDING_RECORD,'exact_published708_binding')
    return validate_binding(read(path))


def frozen_context(primary,binding):
    primary=Path(primary)
    for name,value in binding['frozen_startup_records'].items():
        need(record(primary/name)==value,'every_original_startup_byte_'+name)
    source=read(primary/'execution-context/source.json')
    need(source==binding['actual_source_descriptor'] and source['files']==binding['actual_source_records'],
        'exact_original707_source_descriptor')
    for row in source['files']:
        need(Path(row['name']).name==row['name'] and record(primary/'execution-context'/row['name'])==
            {k:row[k] for k in ('bytes','sha256')},'all_original707_source_bytes')
    return True


def claim_scope(primary,binding,first=None):
    primary=Path(primary);origin=Path(binding['original_primary']);row=binding['case']
    first=read(primary/'first-native-claim.json') if first is None else first
    need(first['kind']=='axone_P8_frozen480_first_physical_claim' and first['schema_version']==1 and
        first['physical_execution_sha256']==KEY and first['case_id']==CASE and first['attempt_id']==ATTEMPT and
        first['execution_node']=='AQUA3060' and first['producer_root']==SOURCE and
        first['producer_bin']==binding['scientific_producer_bin'] and
        first['Train_allowed'] is first['Cal_allowed'] is first['automatic_native_retry_allowed'] is False,
        'one_actual_standalone707_claim')
    observation=first['original_coordinator'];wanted=binding['actors'][0]['observation']['identity']
    need(observation['identity']==wanted and observation['actual_named_Job_membership'] is True and
        observation['current_kernel_identity']['creation_filetime']==wanted['creation_filetime'] and
        observation['kernel_limits']['flags']==8712 and observation['kernel_limits']['memory_bytes']==8*GIB and
        observation['kernel_limits']['maximum_processes']==32,'actual_original_owner_kernel_observation')
    need(first['capacity_admission']==row['central_capacity_admission'] and first['original_parent_inputs']==row['data_inputs'] and
        first['accepted_parent_scope']==row['accepted_parent_scope'] and read(primary/'accepted-admission.json')==row,
        'same705_ticket_and_frozen_parent')
    for value,name in ((observation['request'],'owned-job/request.json'),
        (observation['identity_record'],'owned-job/owned-process.json'),
        (first['original_gate_specification'],'gate-specification.json'),(first['exact_admission'],'accepted-admission.json')):
        exact_ref(primary,origin,value,name)
    return first


def terminal(attempt,*,binding_path=None,publication=None):
    primary=Path(attempt);binding=bindings(primary/'execution-binding.json' if binding_path is None else binding_path)
    need(primary.name==ATTEMPT,'one_original480_attempt')
    document=read(primary/'result.json');marker=read(primary/'closed-controller.json')
    need(document['kind']=='axone_P8_frozen480_Evaluation_case' and document['schema_version']==1 and
        document['finished'] is document['first_claim_consumed'] is True and
        document['case_id']==CASE and document['attempt_id']==ATTEMPT and
        document['producer_root']==SOURCE and document['producer_bin']==binding['scientific_producer_bin'] and
        document['physical_execution_sha256']==KEY and document['Train_executed'] is document['Cal_executed'] is
        document['full_P8_accepted'] is False,'actual_terminal707_scope')
    owner=closed_actor(primary/'owned-job',binding['actors'][0]['expected'],OWNER_LIMITS)
    need(owner['result']==read(primary/'owner.json')==marker['actual_closed_owner'] and marker['complete'] is True and
        marker['producer_root']==SOURCE and marker['producer_bin']==binding['scientific_producer_bin'] and
        marker['Native_replayed'] is marker['scientific_reading_complete'] is False and
        marker['original_primary']==binding['original_primary'],'actual_case_closed_not_an_inferred_wrapper_exit')
    exact_ref(primary,binding['original_primary'],marker['case_result'],'result.json')
    frozen_context(primary,binding);claim_scope(primary,binding)
    durable=publication is None
    if durable:publication=read(primary/'case-publication.json')
    else:need(not (primary/'case-publication.json').exists(),'candidate_only_before_marker')
    need(publication['complete'] is True and publication['original_primary']==binding['original_primary'] and
        publication['case_id']==CASE and publication['attempt_id']==ATTEMPT and
        publication['Native_executed'] is publication['new_claims_created'] is publication['new_reservations_created'] is
        publication['scientific_completion_attested'] is False,'publication_is_metadata_not_scientific_acceptance')
    expected=dict(origin_primary=binding['original_primary'],admission=binding['case'],execution_node='AQUA3060')
    publication_scope(primary,publication,expected)
    need(1<=len(publication['files'])<=50000 and
        sum(v['bytes'] for v in publication['files'].values())==publication['total_bytes']<=8*GIB,'bounded_whole_publication')
    actual,_=inventory(primary,8*GIB,50000)
    if durable:actual.pop('case-publication.json')
    need(actual==publication['files'],'complete_publication_no_missing_or_extra_files')
    positive=False;issues=[]
    try:
        native=closed_actor(primary/'native-gate/process',binding['actors'][1]['expected'],NATIVE_LIMITS)
        positive=capture(primary,expected,native,document) and owner['natural_success'] and owner['reported_peak_within_budget']
    except Exception as error:issues.append(dict(type=type(error).__name__,reason=str(error)))
    return dict(role='native',process_closure='bound_windows_job_closed',execution_node='AQUA3060',
        execution_scope='P8_standalone_frozen480_Evaluation',complete=document['complete'],
        native_checks_passed=document.get('native_checks_passed',False),reported_models_executed=document.get('Native_executed',False),
        positive_closed_Native_evidence_complete=bool(positive),provenance_issues=issues,
        publication_record_durable=durable,original_native_startup_proven=True,
        original_scientific_owner_closed=True,independent_Evaluation_data_semantics_read=False,
        full_P8_accepted=False,scientific_verdict=None)
