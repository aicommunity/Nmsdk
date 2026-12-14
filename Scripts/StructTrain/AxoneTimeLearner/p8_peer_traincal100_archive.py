"""Archive the original closed peer551 Train/Cal, including negative outcomes.

This contract binds transported actual actors, source contexts and private
runtime bytes. It neither evaluates Train/Cal science nor relabels a peer as15.
Missing runtime evidence stays explicit; a closed failure can still be sealed.
"""
from pathlib import Path
from p8_peer_closed_transport import read,record,closed_actor,natural

GIB=1024**3
SOURCE551='07086b5315c278d3fcee551fc2cccd35be76314d'
BIN551='d6749de1bb6b0e727fcfde787be12c08eb402c2f'
SOURCE554='d49a5c8d4b94df6c4eede7e42fc47f5603f3d1ff'
BIN554='8401b743723665e538c5dce303e9f344f78685f9'
CASE='p8s_span100_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-traincal551-n14-span100-r01-seq-01'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
KEY='870f37cde1839b812905fd3590a657d36edccb53cdb5d8e6a2a1d3efecf6725c'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'


def need(condition,reason):
    if not condition:raise ValueError('p8_peer_traincal100_archive_'+reason)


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
        document['execution_node']=='RYZEN7-5825U' and document['execution_scope']=='P8_first_private_span100_TrainCal' and
        document['case_id']==CASE and document['attempt_id']==ATTEMPT and document['expected_cases']==1 and
        document['selected_test_id']==ID and document['producer_root']==SOURCE551 and document['producer_bin']==BIN551 and
        document['finished'] is True and (document['complete'] is True or bool(document.get('error'))),'exact_terminal_peer_scope')
    for key in ('independent_Test_executed','Train25_reexecuted','compiler_executed','scientific_reading_complete','full_P8_accepted'):
        need(document[key] is False,'no_unearned_scope_'+key)
    transport=read(attempt/'peer-transport554.json');evidence=transport['evidence']
    need(transport['complete'] is True and transport['producer_root']==SOURCE554 and transport['producer_bin']==BIN554 and
        transport['execution_node']=='RYZEN7-5825U' and transport['authoritative_destination']==str(attempt) and
        transport['positive_and_closed_negative_outcomes_retained'] is True and
        transport['Native_replayed'] is transport['scientific_reading_attested'] is transport['full_P8_accepted'] is False,
        'actual_closed_peer_publication_scope')
    need(1<=len(transport['files'])<=50000 and sum(v['bytes'] for v in transport['files'].values())==transport['total_origin_bytes']<=8*GIB,
        'bounded_whole_origin_inventory')
    for name,value in transport['files'].items():need(record(member(attempt,name))==value,'every_transported_origin_file')
    publication=attempt/'publication554';published=read(publication/'closed-publication.json')
    need(published['complete'] is True and published['producer_root']==SOURCE554 and published['producer_bin']==BIN554 and
        published['origin_node']=='RYZEN7-5825U' and published['Native_executed'] is published['models_executed'] is False,
        'actual_closed554_controller')
    for name,value in published['files'].items():need(record(member(publication,name))==value,'every_closed_publication_receipt')
    owner=bound_actor(attempt/'owned-job',296,'134414275279016222',
        'Local\\AxoneWorker-86f67250-a411-4f77-98a3-f4efcf851197',8*GIB,32,118800)
    publisher=bound_actor(publication/'owned-job',19960,'134414298155562636',
        'Local\\AxoneWorker-cc7e8ef0-5f54-4369-b77d-0e2f05fec4bc',2*GIB,16,122400)
    need(owner==evidence['actual_closed_owner'] and owner['result']==read(attempt/'owner.json') and
        natural(publisher['result']) and publisher['result']==published['actual_closed_publication_worker']==read(publication/'owner.json') and
        read(publication/'verification.json')['complete'] is True,'bound_actual_closed_owner_and_publisher')
    native=bound_actor(attempt/'native-gate/process',14596,'134414275486211376',
        'Local\\TimeLearner-46e11bed-1f4f-406a-9bb1-f5cb5583871f',6*GIB,16,108000)
    if evidence['actual_closed_Native'] is not None:need(native==evidence['actual_closed_Native'],'same_published_actual_native')
    if 'native_process' in document:need(native['result']==document['native_process'],'same_original_native_result')
    need(document['native_launch_consumed'] is True and document['models_executed'] is True and
        document['physical_execution_sha256']==KEY,'actual_original_claim_consumed')
    claim=read(attempt/'first-native-claim.json');specification=read(attempt/'gate-specification.json');manifest=read(attempt/'runtime.json')
    need(claim['kind']=='axone_P8_private_TrainCal_first_physical_claim' and claim['schema_version']==2 and
        claim['producer_root']==SOURCE551 and claim['producer_bin']==BIN551 and claim['case_id']==CASE and claim['attempt_id']==ATTEMPT and
        claim['physical_execution_sha256']==KEY and claim['runtime_fingerprint']==manifest['runtime_fingerprint']==FP and
        claim['data_inputs']==specification['data_inputs'] and len(specification['data_inputs'])==2 and
        claim['automatic_native_retry_allowed'] is claim['independent_Test_available_to_training'] is False,'exact_original_physical_claim')
    need(specification['schema_version']==8 and specification['expected_test_ids']==[ID] and specification['maximum_wall_seconds']==108000 and
        specification['process_limits']==dict(memory_bytes=6*GIB,maximum_processes=16) and
        specification['cooperative_runtime_capture'] is True and specification['artifact_directories']=={} and
        native['request']['runtime']==manifest,'actual_declared_native_request')
    origin=Path(transport['origin']);need(origin==Path(r'C:\Projects\nmsdk-axone-control\p8-peer551-ryzen7-5825u-01'),'original_peer_location')
    observed=claim['original_coordinator'];identity=owner['identity'];kernel=observed['current_kernel_identity']
    need(observed['kind']=='axone_current_owned_coordinator_observation' and observed['schema_version']==1 and
        observed['identity']==identity and kernel['creation_filetime']==identity['creation_filetime'] and
        Path(kernel['executable'])==Path(identity['executable']) and observed['actual_named_Job_membership'] is True and
        observed['process_created_or_stopped_by_this_function'] is observed['models_executed_by_this_function'] is False,
        'original_schema2_kernel_identity_and_named_Job_membership')
    limits=observed['kernel_limits']
    need(limits['flags']==8712 and limits['memory_bytes']==8*GIB and limits['maximum_processes']==32 and
        0<=limits['peak_job_memory_bytes']<=8*GIB,'original_schema2_kernel_limits')
    for value,name in ((observed['request'],'owned-job/request.json'),
        (observed['identity_record'],'owned-job/owned-process.json'),
        (claim['original_gate_specification'],'gate-specification.json')):
        need(Path(value['path'])==origin/name and record(member(attempt,name))=={k:value[k] for k in ('bytes','sha256')},
            'original_schema2_exact_actor_and_gate_references_after_transport')
    for row in specification['data_inputs']:
        relative=Path(row['path']).relative_to(origin);expected={k:row[k] for k in ('bytes','sha256')}
        need(record(member(attempt,str(relative)))==record(attempt/'native-gate/native-inputs'/row['name'])==expected,'actual_private_and_staged_input_bytes')
    need(record(attempt/'inputs/runtime-case.json')==dict(bytes=39902,sha256='d253cbcedc796750b388ea230c615110ed29791dad62c46b5936d1729f7ee19d'),
        'unchanged_published_runtime_case')
    source=source_context(attempt/'execution-context',SOURCE551,BIN551,6)
    need(source==transport['original_parent_source'],'same_original_source_descriptor')
    source_context(publication/'execution-context',SOURCE554,BIN554,6)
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
        execution_scope='P8_first_private_span100_TrainCal',complete=document['complete'],native_checks_passed=document['native_checks_passed'],
        process_evidence={k:native['result'][k] for k in ('execution','validity','runtime_provenance','cooperative_capture')},
        positive_closed_Native_evidence_complete=positive,provenance_issues=evidence['provenance_issues'],
        reported_models_executed=document['models_executed'],negative_outcomes_preserved=True,
        independent_TrainCal_data_semantics_read=False,independent_Test_performed=False,full_P8_accepted=False,scientific_verdict=None)
