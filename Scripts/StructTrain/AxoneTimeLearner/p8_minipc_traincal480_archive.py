"""Archive the original closed MINIPC589 Train/Cal, including negative outcomes.

This contract binds transported actual actors, source contexts and private
runtime bytes. It neither evaluates Train/Cal science nor relabels a peer as15.
Missing runtime evidence stays explicit; a closed failure can still be sealed.
"""
from pathlib import Path
from p8_peer_closed_transport import read,record,closed_actor,natural

GIB=1024**3
SOURCE589='4ab161867f481cabe437bca55435834345d337e5'
BIN589='77a2eb36b2225f829238d95bd858b08478027aff'
SOURCE590='da3fea4c798b7a78476e7682597f830a1f102414'
BIN590='6e980c5f8ae7a5f7a40b6ec16bfa9acdb25b756f'
CASE='p8s_span480_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-traincal583-n14-span480-r01-seq-01'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
KEY='35b23993c419c29e47f530d3e93ea88738e355c9b0c9d2f556d89246d933ecb0'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'


def need(condition,reason):
    if not condition:raise ValueError('p8_minipc_traincal480_archive_'+reason)


def member(root,name):
    value=Path(name);need(not value.is_absolute() and not value.drive and '..' not in value.parts,'relative_member')
    path=root/value;need(path.resolve(strict=True).is_relative_to(root.resolve(strict=True)),'private_member');return path


def source_context(root,commit,bin_commit,count):
    source=read(root/'source.json')
    need(source['root_commit']==commit and source['bin_commit']==bin_commit and len(source['files'])==count,'declared_execution_source')
    for row in source['files']:need(record(member(root,row['name']))=={k:row[k] for k in ('bytes','sha256')},'every_execution_source_file')
    return source


def bound_actor(path,pid,created,job,memory,processes,wall):
    return closed_actor(path,dict(pid=pid,creation_filetime=created,job=job),
        dict(memory_bytes=memory,maximum_processes=processes,maximum_wall_seconds=wall))


def claim_identity(claim,attempt,identity):
    """Audit the retained original kernel binding without querying a reused PID."""
    attempt=Path(attempt);origin=Path(r'C:\Projects\nmsdk-axone-control\p8-peer589-minipc-01')
    need(claim['kind']=='axone_P8_private_TrainCal_first_physical_claim' and claim['schema_version']==2 and
        claim['producer_root']==SOURCE589 and claim['producer_bin']==BIN589 and claim['execution_node']=='MINIPC' and
        claim['case_id']==CASE and claim['attempt_id']==ATTEMPT and claim['physical_execution_sha256']==KEY and
        claim['runtime_fingerprint']==FP and claim['automatic_native_retry_allowed'] is
        claim['independent_Test_available_to_training'] is False,'original_claim_scope')
    observed=claim['original_coordinator'];kernel=observed['current_kernel_identity']
    need(identity['pid']==13396 and identity['creation_filetime']=='134414596747226656' and
        identity['job_name']=='Local\\AxoneWorker-18fbb3c0-e835-42f6-9ec1-ebd623370cf3','original_owner_identity')
    need(observed['kind']=='axone_current_owned_coordinator_observation' and observed['schema_version']==1 and
        observed['identity']==identity and kernel['creation_filetime']==identity['creation_filetime'] and
        Path(kernel['executable'])==Path(identity['executable']) and observed['actual_named_Job_membership'] is True and
        observed['process_created_or_stopped_by_this_function'] is observed['models_executed_by_this_function'] is False,
        'original_kernel_identity_and_membership')
    limits=observed['kernel_limits']
    need(limits['flags']==8712 and limits['memory_bytes']==8*GIB and limits['maximum_processes']==32 and
        0<=limits['peak_job_memory_bytes']<=8*GIB,'original_kernel_limits')
    for value,name in ((observed['request'],'owned-job/request.json'),
        (observed['identity_record'],'owned-job/owned-process.json'),
        (claim['original_gate_specification'],'gate-specification.json')):
        need(Path(value['path'])==origin/name and record(member(attempt,name))=={k:value[k] for k in ('bytes','sha256')},
            'original_actor_and_gate_references')
    need(claim['exact_Git_configuration']==dict(bytes=39709,sha256='bd7b55930cf8c34e04a230eb91b4d5888366e129fd89506368127b2d441b032c') and
        claim['exact_Git_placement']==dict(bytes=4527,sha256='13ec8f6d72e910f3ec509e0ace3dfa09aa30bf0394d707acf04260b3126d82d9'),
        'unchanged_configuration_and_explicit_MINIPC_placement')


def terminal(attempt):
    attempt=Path(attempt);document=read(attempt/'result.json')
    need(document['kind']=='axone_windows_peer_p8_traincal_native_gate' and document['schema_version']==1 and
        document['execution_node']=='MINIPC' and document['execution_scope']=='P8_first_private_span480_TrainCal_MINIPC' and
        document['case_id']==CASE and document['attempt_id']==ATTEMPT and document['expected_cases']==1 and
        document['selected_test_id']==ID and document['producer_root']==SOURCE589 and document['producer_bin']==BIN589 and
        document['finished'] is True and (document['complete'] is True or bool(document.get('error'))),'exact_terminal_peer_scope')
    for key in ('independent_Test_executed','Train25_reexecuted','compiler_executed','scientific_reading_complete','full_P8_accepted'):
        need(document[key] is False,'no_unearned_scope_'+key)
    transport=read(attempt/'peer-transport590.json');evidence=transport['evidence']
    need(transport['complete'] is True and transport['producer_root']==SOURCE590 and transport['producer_bin']==BIN590 and
        transport['execution_node']=='MINIPC' and transport['authoritative_destination']==str(attempt) and
        transport['positive_and_closed_negative_outcomes_retained'] is True and
        transport['Native_replayed'] is transport['scientific_reading_attested'] is transport['full_P8_accepted'] is False,
        'actual_closed_peer_publication_scope')
    need(1<=len(transport['files'])<=50000 and sum(v['bytes'] for v in transport['files'].values())==transport['total_origin_bytes']<=8*GIB,
        'bounded_whole_origin_inventory')
    for name,value in transport['files'].items():need(record(member(attempt,name))==value,'every_transported_origin_file')
    publication=attempt/'publication590';published=read(publication/'closed-publication.json')
    need(published['complete'] is True and published['producer_root']==SOURCE590 and published['producer_bin']==BIN590 and
        published['origin_node']=='MINIPC' and published['Native_executed'] is published['models_executed'] is False,
        'actual_closed590_controller')
    for name,value in published['files'].items():need(record(member(publication,name))==value,'every_closed_publication_receipt')
    owner=bound_actor(attempt/'owned-job',13396,'134414596747226656',
        'Local\\AxoneWorker-18fbb3c0-e835-42f6-9ec1-ebd623370cf3',8*GIB,32,118800)
    publisher=bound_actor(publication/'owned-job',5096,'134414600314137394',
        'Local\\AxoneWorker-267a57a7-b857-4082-96c7-06b75b5d7171',2*GIB,16,122400)
    need(owner==evidence['actual_closed_owner'] and owner['result']==read(attempt/'owner.json') and
        natural(publisher['result']) and publisher['result']==published['actual_closed_publication_worker']==read(publication/'owner.json') and
        read(publication/'verification.json')['complete'] is True,'bound_actual_closed_owner_and_publisher')
    native=bound_actor(attempt/'native-gate/process',4940,'134414596899720635',
        'Local\\TimeLearner-c160f70c-5217-4645-949a-55b3bf7cf8ea',6*GIB,16,108000)
    if evidence['actual_closed_Native'] is not None:need(native==evidence['actual_closed_Native'],'same_published_actual_native')
    if 'native_process' in document:need(native['result']==document['native_process'],'same_original_native_result')
    need(document['native_launch_consumed'] is True and document['models_executed'] is True and
        document['physical_execution_sha256']==KEY,'actual_original_claim_consumed')
    claim=read(attempt/'first-native-claim.json');specification=read(attempt/'gate-specification.json');manifest=read(attempt/'runtime.json')
    need(claim['kind']=='axone_P8_private_TrainCal_first_physical_claim' and claim['schema_version']==2 and
        claim['producer_root']==SOURCE589 and claim['producer_bin']==BIN589 and claim['case_id']==CASE and claim['attempt_id']==ATTEMPT and
        claim['physical_execution_sha256']==KEY and claim['runtime_fingerprint']==manifest['runtime_fingerprint']==FP and
        claim['data_inputs']==specification['data_inputs'] and len(specification['data_inputs'])==2 and
        claim['automatic_native_retry_allowed'] is claim['independent_Test_available_to_training'] is False,'exact_original_physical_claim')
    need(specification['schema_version']==8 and specification['expected_test_ids']==[ID] and specification['maximum_wall_seconds']==108000 and
        specification['process_limits']==dict(memory_bytes=6*GIB,maximum_processes=16) and
        specification['cooperative_runtime_capture'] is True and specification['artifact_directories']=={} and
        native['request']['runtime']==manifest,'actual_declared_native_request')
    origin=Path(transport['origin']);need(origin==Path(r'C:\Projects\nmsdk-axone-control\p8-peer589-minipc-01'),'original_peer_location')
    identity=owner['identity']
    for row in specification['data_inputs']:
        relative=Path(row['path']).relative_to(origin);expected={k:row[k] for k in ('bytes','sha256')}
        need(record(member(attempt,str(relative)))==record(attempt/'native-gate/native-inputs'/row['name'])==expected,'actual_private_and_staged_input_bytes')
    need(record(attempt/'inputs/runtime-case.json')==dict(bytes=39709,sha256='bd7b55930cf8c34e04a230eb91b4d5888366e129fd89506368127b2d441b032c'),
        'unchanged_published_runtime_case')
    claim_identity(claim,attempt,identity)
    controller=read(attempt/'closed-controller.json')
    need(controller['complete'] is True and controller['producer_root']==SOURCE589 and controller['producer_bin']==BIN589 and
        controller['actual_closed_owner']==owner['result'] and controller['case_complete']==document['complete'] and
        controller['case_result']==dict(path=str(origin/'result.json'),**record(attempt/'result.json')) and
        controller['Native_replayed'] is controller['scientific_reading_complete'] is False,'original_closed_parent_controller')
    need(record(attempt/'memory-adapter-checks.json')==dict(bytes=5518,sha256='2180aa466b704f9124b3f498fad9aa315a3b47f59889773fadc4815f0d8ab58b'),
        'three_actual_preclaim_memory_controls')
    source=source_context(attempt/'execution-context',SOURCE589,BIN589,8)
    need(source==transport['original_parent_source'],'same_original_source_descriptor')
    source_context(publication/'execution-context',SOURCE590,BIN590,6)
    rows=[manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries'],*manifest['runtime_auxiliary_files'].values()]
    need(len(rows)==20 and len({Path(r['path']).name.casefold() for r in rows})==20,'same_twenty_runtime_assets')
    for row in rows:need(record(attempt/'runtime'/Path(row['path']).name)==dict(bytes=row['size'],sha256=row['sha256']),'every_relocated_private_runtime_asset')
    need(evidence['runtime_fingerprint']==FP and record(attempt/'result.json')=={k:evidence['case_result'][k] for k in ('bytes','sha256')},
        'same_original_case_result_and_runtime')
    positive=evidence['positive_closed_Native_evidence_complete']
    if positive:
        need(not evidence['provenance_issues'] and evidence['peer_module_bytes_checked_at_publication'] is True and
            native['natural_success'] is native['reported_peak_within_budget'] is owner['natural_success'] is True and
            native['result']['cooperative_capture']=='completed' and native['result']['runtime_provenance']=='loaded_files_captured' and
            document['complete'] is document['native_checks_passed'] is True and document['gate']['assertion_status']=='passed',
            'no_positive_capture_without_actual_complete_evidence')
    return dict(role='native',process_closure='bound_windows_job_closed',execution_node='MINIPC',
        execution_scope='P8_first_private_span480_TrainCal_MINIPC',complete=document['complete'],native_checks_passed=document['native_checks_passed'],
        process_evidence={k:native['result'][k] for k in ('execution','validity','runtime_provenance','cooperative_capture')},
        positive_closed_Native_evidence_complete=positive,provenance_issues=evidence['provenance_issues'],
        reported_models_executed=document['models_executed'],negative_outcomes_preserved=True,
        independent_TrainCal_data_semantics_read=False,independent_Test_performed=False,full_P8_accepted=False,scientific_verdict=None)
