"""Archive the original first local568 Train/Cal, including negative outcomes.

This contract binds transported actual actors, source contexts and private
runtime bytes. It neither evaluates Train/Cal science nor relabels a peer as15.
Missing runtime evidence stays explicit; a closed failure can still be sealed.
"""
from pathlib import Path
from p8_peer_closed_transport import read,record,closed_actor,natural

GIB=1024**3
SOURCE568='b6d5d99d31c5a32f7250e6a5b1db18326c9c1fa0'
BIN568='56f2e5043feef6018f6b5b61f024f5c99d819b20'
SOURCE569='bb306354c5474b52e1cd381b0e26a4f9b9620956'
BIN569='640f66d7f69d5173f3521a2e61a9359c9ca68677'
CASE='p8s_span25_r01_same_o7_uniform_teacher_plastic_seq'
ATTEMPT='p8-local567-n14-span25-r01-teacher-plastic-01'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
KEY='805326341f0c6ef0c94a86bfff36ca574b2ce33b49b076aa83c1d05e2debf0d9'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'


def need(condition,reason):
    if not condition:raise ValueError('p8_peer_local_traincal_archive_'+reason)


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


def claim_scope(first):
    """Check the permanent original observation; closure needs transported files."""
    need(first['kind']=='axone_P8_private_TrainCal_first_physical_claim' and first['schema_version']==2 and
        first['producer_root']==SOURCE568 and first['producer_bin']==BIN568 and first['case_id']==CASE and
        first['attempt_id']==ATTEMPT and first['physical_execution_sha256']==KEY and first['runtime_fingerprint']==FP,
        'exact_original_first_local_claim_scope')
    observed=first['original_coordinator'];identity=observed['identity'];kernel=observed['current_kernel_identity']
    need(identity['pid']==16084 and identity['creation_filetime']==kernel['creation_filetime']=='134414400230195794' and
        identity['job_name']=='Local\\AxoneWorker-4a36be7a-4b18-4a77-b5da-3b07cfa1aa3e' and
        Path(identity['executable'])==Path(kernel['executable']) and observed['actual_named_Job_membership'] is True and
        observed['kernel_limits']['flags']==8712 and observed['kernel_limits']['memory_bytes']==8*GIB and
        observed['kernel_limits']['maximum_processes']==32,'original_first_local_kernel_observation')
    gate=first['original_gate_specification']
    need(gate['bytes']==1200 and gate['sha256']=='787b201d3dfbe961529f4fa9e87af24c9f5f3ba60488b338b61d1c039a1acdce' and
        Path(gate['path'])==Path(r'C:\Projects\nmsdk-axone-control\p8-peer568-ryzen7-5825u-01\gate-specification.json'),
        'original_first_local_gate_reference')


def terminal(attempt):
    attempt=Path(attempt);document=read(attempt/'result.json')
    need(document['kind']=='axone_windows_peer_cohost_p8_local_traincal_native_gate' and document['schema_version']==1 and
        document['execution_node']=='RYZEN7-5825U' and document['execution_scope']=='P8_first_private_span25_teacher_plastic_cohost_TrainCal' and
        document['case_id']==CASE and document['attempt_id']==ATTEMPT and document['expected_cases']==1 and
        document['selected_test_id']==ID and document['producer_root']==SOURCE568 and document['producer_bin']==BIN568 and
        document['finished'] is True and (document['complete'] is True or bool(document.get('error'))),'exact_terminal_peer_scope')
    for key in ('independent_Test_executed','Train25_reexecuted','compiler_executed','scientific_reading_complete','full_P8_accepted'):
        need(document[key] is False,'no_unearned_scope_'+key)
    transport=read(attempt/'peer-transport569.json');evidence=transport['evidence']
    need(transport['complete'] is True and transport['producer_root']==SOURCE569 and transport['producer_bin']==BIN569 and
        transport['execution_node']=='RYZEN7-5825U' and transport['authoritative_destination']==str(attempt) and
        transport['positive_and_closed_negative_outcomes_retained'] is True and
        transport['Native_replayed'] is transport['scientific_reading_attested'] is transport['full_P8_accepted'] is False,
        'actual_closed_peer_publication_scope')
    need(1<=len(transport['files'])<=50000 and sum(v['bytes'] for v in transport['files'].values())==transport['total_origin_bytes']<=8*GIB,
        'bounded_whole_origin_inventory')
    for name,value in transport['files'].items():need(record(member(attempt,name))==value,'every_transported_origin_file')
    publication=attempt/'publication569';published=read(publication/'closed-publication.json')
    need(published['complete'] is True and published['producer_root']==SOURCE569 and published['producer_bin']==BIN569 and
        published['origin_node']=='RYZEN7-5825U' and published['Native_executed'] is published['models_executed'] is False,
        'actual_closed569_controller')
    for name,value in published['files'].items():need(record(member(publication,name))==value,'every_closed_publication_receipt')
    owner=bound_actor(attempt/'owned-job',16084,'134414400230195794',
        'Local\\AxoneWorker-4a36be7a-4b18-4a77-b5da-3b07cfa1aa3e',8*GIB,32,118800)
    publisher=bound_actor(publication/'owned-job',10616,'134414443356152371',
        'Local\\AxoneWorker-a3792415-4569-4191-99ff-bc62645e7067',2*GIB,16,122400)
    need(owner==evidence['actual_closed_owner'] and owner['result']==read(attempt/'owner.json') and
        natural(publisher['result']) and publisher['result']==published['actual_closed_publication_worker']==read(publication/'owner.json') and
        read(publication/'verification.json')['complete'] is True,'bound_actual_closed_owner_and_publisher')
    marker=read(attempt/'closed-controller.json')
    need(marker['complete'] is True and marker['producer_root']==SOURCE568 and marker['producer_bin']==BIN568 and
        marker['actual_closed_owner']==owner['result'] and marker['case_complete']==document['complete'] and
        marker['Native_replayed'] is marker['scientific_reading_complete'] is False,'original_closed_parent_controller')
    need(record(attempt/'result.json')=={k:marker['case_result'][k] for k in ('bytes','sha256')},'closed_controller_case_bytes')
    publication_checks=read(publication/'closed-control-helper-checks.json')
    need(publication_checks['complete'] is True and publication_checks['actual_checks']==15 and
        publication_checks['models_executed'] is publication_checks['Native_replayed'] is False and
        len(publication_checks['closed_controller_and_existing_context_controls'])==5,'actual_fifteen_publication_controls')
    native=bound_actor(attempt/'native-gate/process',20560,'134414400340695609',
        'Local\\TimeLearner-64ab2c60-13f5-4259-b929-cabcf97475ad',6*GIB,16,108000)
    if evidence['actual_closed_Native'] is not None:need(native==evidence['actual_closed_Native'],'same_published_actual_native')
    if 'native_process' in document:need(native['result']==document['native_process'],'same_original_native_result')
    need(document['native_launch_consumed'] is True and document['models_executed'] is True and
        document['physical_execution_sha256']==KEY,'actual_original_claim_consumed')
    claim=read(attempt/'first-native-claim.json');claim_scope(claim)
    specification=read(attempt/'gate-specification.json');manifest=read(attempt/'runtime.json')
    need(claim['kind']=='axone_P8_private_TrainCal_first_physical_claim' and claim['schema_version']==2 and
        claim['producer_root']==SOURCE568 and claim['producer_bin']==BIN568 and claim['case_id']==CASE and claim['attempt_id']==ATTEMPT and
        claim['physical_execution_sha256']==KEY and claim['runtime_fingerprint']==manifest['runtime_fingerprint']==FP and
        claim['data_inputs']==specification['data_inputs'] and len(specification['data_inputs'])==2 and
        claim['automatic_native_retry_allowed'] is claim['independent_Test_available_to_training'] is False,'exact_original_physical_claim')
    need(specification['schema_version']==8 and specification['expected_test_ids']==[ID] and specification['maximum_wall_seconds']==108000 and
        specification['process_limits']==dict(memory_bytes=6*GIB,maximum_processes=16) and
        specification['cooperative_runtime_capture'] is True and specification['artifact_directories']=={} and
        native['request']['runtime']==manifest,'actual_declared_native_request')
    origin=Path(transport['origin']);need(origin==Path(r'C:\Projects\nmsdk-axone-control\p8-peer568-ryzen7-5825u-01'),'original_peer_location')
    need(Path(marker['case_result']['path'])==origin/'result.json','original_closed_controller_reference_after_transport')
    controller_reading=read(publication/'actual-closed-controller.json')
    need(controller_reading['complete'] is True and controller_reading['models_executed'] is False and
        Path(controller_reading['marker']['path'])==origin/'closed-controller.json' and
        record(attempt/'closed-controller.json')=={k:controller_reading['marker'][k] for k in ('bytes','sha256')},
        'publication_waited_for_actual_final_marker')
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
    need(record(attempt/'inputs/runtime-case.json')==dict(bytes=39981,sha256='0e7f1442e63948f369b73bfe2822faab591aa416f0f1c23524d64409af19b75c'),
        'unchanged_published_runtime_case')
    checks=attempt/'cohost-helper-checks.json';captured=read(checks)
    need(record(checks)==dict(bytes=11069,sha256='1fbcf7d27a15faafd504bc1b7747ffa2917750c2262d594420a547e4a5502f6c') and
        captured['complete'] is True and captured['actual_checks']==7 and captured['models_executed'] is
        captured['processes_created_or_stopped_by_controls'] is False and
        Path(claim['cohost_helper_checks']['path'])==origin/'cohost-helper-checks.json' and
        record(checks)=={k:claim['cohost_helper_checks'][k] for k in ('bytes','sha256')},'actual_original_preclaim_cohost_checks')
    admission=claim['central566_admission'];relative=Path('Reviews/p8-local25-peer566-admission-01/peer-admission.json')
    canonical=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')/relative
    aliases=[Path(r'E:\Nmsdk-AxoneTimeLearner-Data'),Path(r'Y:\Nmsdk-AxoneTimeLearner-Data'),
        Path(r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data')]
    need(Path(admission['path']) in [v/relative for v in aliases] and
        {k:admission[k] for k in ('bytes','sha256')}==record(canonical)==
        dict(bytes=4612,sha256='c461debf5934aa96ed9322b89e5d5ae6df80a9c987cda0a6a9801938924bc689'),
        'same_original566_admission_through_known_archive_alias')
    source=source_context(attempt/'execution-context',SOURCE568,BIN568,8)
    need(source==transport['original_parent_source'],'same_original_source_descriptor')
    source_context(publication/'execution-context',SOURCE569,BIN569,6)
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
        guard=document['resource_report'];preflight=read(attempt/'resource-preflight.json');memory=guard['cohost_memory_guard']
        need(guard['stop_requested'] is guard['process_termination_performed_by_this_guard'] is False and
            preflight['own_cohost_lane_held'] is True and preflight['original551_locks_or_limits_modified'] is
            preflight['original551_peer_native_lock_acquired'] is preflight['central15_Native_lock_acquired'] is False and
            memory['actual_OS_provider'] is memory['only_own_cancel_file_written'] is True and
            memory['process_termination_performed_by_this_guard'] is False and memory['samples']>=1 and
            memory['minimum_observed_available_bytes']>=2*GIB and memory['lane']['minimum_total_physical_bytes']==18*GIB,
            'actual_cohost_guard_for_positive_provenance')
    return dict(role='native',process_closure='bound_windows_job_closed',execution_node='RYZEN7-5825U',
        execution_scope='P8_first_private_span25_teacher_plastic_cohost_TrainCal',complete=document['complete'],native_checks_passed=document['native_checks_passed'],
        process_evidence={k:native['result'][k] for k in ('execution','validity','runtime_provenance','cooperative_capture')},
        positive_closed_Native_evidence_complete=positive,provenance_issues=evidence['provenance_issues'],
        reported_models_executed=document['models_executed'],negative_outcomes_preserved=True,
        independent_TrainCal_data_semantics_read=False,independent_Test_performed=False,full_P8_accepted=False,scientific_verdict=None)
