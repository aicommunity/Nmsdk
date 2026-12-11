"""Archive the original closed peer541 Train/Cal, including negative outcomes.

This contract binds transported actual actors, source contexts and private
runtime bytes. It neither evaluates Train/Cal science nor relabels a peer as15.
Missing runtime evidence stays explicit; a closed failure can still be sealed.
"""
from pathlib import Path
from p8_peer_closed_transport import read,record,closed_actor,natural

GIB=1024**3
SOURCE541='b0a66e59586232e873ff528879006a0fbfc07d26'
BIN541='bb4ca727284137eba8542b97131de988a144ca93'
SOURCE542='363ecdd326c24f1c7ccbd29bb3379158d4e63794'
BIN542='4581cf3418c32c086ff250efa4a13f1d3b95488a'
CASE='p8s_span50_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-traincal541-n14-span50-r01-seq-01'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
KEY='88446329c280f6cb0e7c41889cef9b824184d49ebcf36f1be1851d7a524b1591'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'


def need(condition,reason):
    if not condition:raise ValueError('p8_peer_traincal_archive_'+reason)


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


def terminal(attempt):
    attempt=Path(attempt);document=read(attempt/'result.json')
    need(document['kind']=='axone_windows_peer_p8_traincal_native_gate' and document['schema_version']==1 and
        document['execution_node']=='RYZEN7-5825U' and document['execution_scope']=='P8_first_private_span50_TrainCal' and
        document['case_id']==CASE and document['attempt_id']==ATTEMPT and document['expected_cases']==1 and
        document['selected_test_id']==ID and document['producer_root']==SOURCE541 and document['producer_bin']==BIN541 and
        document['finished'] is True and (document['complete'] is True or bool(document.get('error'))),'exact_terminal_peer_scope')
    for key in ('independent_Test_executed','Train25_reexecuted','compiler_executed','scientific_reading_complete','full_P8_accepted'):
        need(document[key] is False,'no_unearned_scope_'+key)
    transport=read(attempt/'peer-transport542.json');evidence=transport['evidence']
    need(transport['complete'] is True and transport['producer_root']==SOURCE542 and transport['producer_bin']==BIN542 and
        transport['execution_node']=='RYZEN7-5825U' and transport['authoritative_destination']==str(attempt) and
        transport['positive_and_closed_negative_outcomes_retained'] is True and
        transport['Native_replayed'] is transport['scientific_reading_attested'] is transport['full_P8_accepted'] is False,
        'actual_closed_peer_publication_scope')
    need(1<=len(transport['files'])<=50000 and sum(v['bytes'] for v in transport['files'].values())==transport['total_origin_bytes']<=8*GIB,
        'bounded_whole_origin_inventory')
    for name,value in transport['files'].items():need(record(member(attempt,name))==value,'every_transported_origin_file')
    publication=attempt/'publication542';published=read(publication/'closed-publication.json')
    need(published['complete'] is True and published['producer_root']==SOURCE542 and published['producer_bin']==BIN542 and
        published['origin_node']=='RYZEN7-5825U' and published['Native_executed'] is published['models_executed'] is False,
        'actual_closed542_controller')
    for name,value in published['files'].items():need(record(member(publication,name))==value,'every_closed_publication_receipt')
    owner=bound_actor(attempt/'owned-job',19784,'134414188900277007',
        'Local\\AxoneWorker-f34baf29-6b8e-46fb-813b-69572e2d2bc8',8*GIB,32,118800)
    publisher=bound_actor(publication/'owned-job',1308,'134414206955049149',
        'Local\\AxoneWorker-e4e3134b-b2a5-41ea-ab98-635e6844662e',2*GIB,16,122400)
    need(owner==evidence['actual_closed_owner'] and owner['result']==read(attempt/'owner.json') and
        natural(publisher['result']) and publisher['result']==published['actual_closed_publication_worker']==read(publication/'owner.json') and
        read(publication/'verification.json')['complete'] is True,'bound_actual_closed_owner_and_publisher')
    native=bound_actor(attempt/'native-gate/process',23484,'134414189054514337',
        'Local\\TimeLearner-40efce3f-7226-49dc-9be4-e2bdf0fc1b7d',6*GIB,16,108000)
    if evidence['actual_closed_Native'] is not None:need(native==evidence['actual_closed_Native'],'same_published_actual_native')
    if 'native_process' in document:need(native['result']==document['native_process'],'same_original_native_result')
    need(document['native_launch_consumed'] is True and document['models_executed'] is True and
        document['physical_execution_sha256']==KEY,'actual_original_claim_consumed')
    claim=read(attempt/'first-native-claim.json');specification=read(attempt/'gate-specification.json');manifest=read(attempt/'runtime.json')
    need(claim['kind']=='axone_P8_private_TrainCal_first_physical_claim' and claim['schema_version']==1 and
        claim['producer_root']==SOURCE541 and claim['producer_bin']==BIN541 and claim['case_id']==CASE and claim['attempt_id']==ATTEMPT and
        claim['physical_execution_sha256']==KEY and claim['runtime_fingerprint']==manifest['runtime_fingerprint']==FP and
        claim['data_inputs']==specification['data_inputs'] and len(specification['data_inputs'])==2 and
        claim['automatic_native_retry_allowed'] is claim['independent_Test_available_to_training'] is False,'exact_original_physical_claim')
    need(specification['schema_version']==8 and specification['expected_test_ids']==[ID] and specification['maximum_wall_seconds']==108000 and
        specification['process_limits']==dict(memory_bytes=6*GIB,maximum_processes=16) and
        specification['cooperative_runtime_capture'] is True and specification['artifact_directories']=={} and
        native['request']['runtime']==manifest,'actual_declared_native_request')
    origin=Path(transport['origin']);need(origin==Path(r'C:\Projects\nmsdk-axone-control\p8-peer541-ryzen7-5825u-01'),'original_peer_location')
    for row in specification['data_inputs']:
        relative=Path(row['path']).relative_to(origin);expected={k:row[k] for k in ('bytes','sha256')}
        need(record(member(attempt,str(relative)))==record(attempt/'native-gate/native-inputs'/row['name'])==expected,'actual_private_and_staged_input_bytes')
    need(record(attempt/'inputs/runtime-case.json')==dict(bytes=39809,sha256='7304a3e32e983b3bf4a8783614b9dfa5eceb2319c33340854df0fa07517596c2'),
        'unchanged_published_runtime_case')
    source=source_context(attempt/'execution-context',SOURCE541,BIN541,5)
    need(source==transport['original_541_source'],'same_original_source_descriptor')
    source_context(publication/'execution-context',SOURCE542,BIN542,5)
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
    return dict(role='native',process_closure='bound_windows_job_closed',execution_node='RYZEN7-5825U',
        execution_scope='P8_first_private_span50_TrainCal',complete=document['complete'],native_checks_passed=document['native_checks_passed'],
        process_evidence={k:native['result'][k] for k in ('execution','validity','runtime_provenance','cooperative_capture')},
        positive_closed_Native_evidence_complete=positive,provenance_issues=evidence['provenance_issues'],
        reported_models_executed=document['models_executed'],negative_outcomes_preserved=True,
        independent_TrainCal_data_semantics_read=False,independent_Test_performed=False,full_P8_accepted=False,scientific_verdict=None)
