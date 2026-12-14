"""Adopt a separately closed reader without repeating any scientific execution."""
import copy
import re
import peer_main_pipeline_queue as q

PREVIOUS='8425a6c40bb49066b34d1d4b5e8e947673725c1b'
QUEUE='174170e8c61427766897a4c3b658dc0b8ef3a3a1'
PID=5868
CREATION='134410866969650568'
KIND='axone_peer_main_closed_reader_handoff'


def need(value,reason):q.need(value,'closed_reader_successor_'+reason)


def ready(plan,prior,completed,recovered,recovered_job):
    need(prior.get('kind')=='axone_peer_main_dynamic_queue' and prior.get('queue_source_commit')==QUEUE and
        prior.get('scientific_producer_root')==q.SCIENCE_PRODUCER and prior.get('compiled_root_commit')==q.p.ROOT and
        prior.get('authority_implementation_commit')==PREVIOUS,'original_authority')
    need(prior.get('finished') is False and prior.get('complete') is False and
        all(prior.get(k) is False for k in ('models_executed_by_authority','training_repeated','original_g00_repeated')) and
        prior.get('maximum_nodes')==3 and prior.get('maximum_readers')==2 and prior.get('native_retries_allowed') is False,
        'original_scope')
    rows=prior['groups'];q.validate_rows(plan,rows)
    need([row['group_ordinal'] for row in rows]==list(range(1,12)),'exact_retained_assignments')
    need(prior.get('reader_jobs')=={} and all(row['phase'] in ('complete','technical_closed','published','review') for row in rows),
        'no_live_numeric_reader')
    need([r['group_ordinal'] for r in rows if r['phase']=='review']==[10] and
        [r['group_ordinal'] for r in rows if r['phase']=='technical_closed']==[6],'only_known_reader_refusal')
    closed={row['group_ordinal']:row for row in rows if row['phase']=='complete'}
    need(type(completed) is dict and set(completed)==set(closed),'every_prior_completed_document')
    for group,row in closed.items():
        need(q.reference(row.get('finalizer')),'prior_finalizer_reference')
        q.reader_closed(plan,group,row['execution_node'],completed[group],row['finalizer_owned_job'])
    row=next(row for row in rows if row['group_ordinal']==6)
    q.technical_closed(plan,6,row['execution_node'],row['technical_closure_evidence'],row['technical_closure_owned_job'])
    row=next(row for row in rows if row['group_ordinal']==10)
    need(row['execution_node']=='MINIPC' and type(row.get('error')) is str and row['error'] and
        type(row.get('finalizer_owned_job')) is dict and row['finalizer_owned_job'].get('all_processes_closed') is True and
        row['finalizer_owned_job'].get('returncode')==1,'retained_failed_finalizer')
    # This gate accepts closed outcomes. Cal/TP/FP/FN are never acceptance predicates.
    q.reader_closed(plan,10,'MINIPC',recovered,recovered_job)
    need(re.fullmatch('[0-9a-f]{40}',prior.get('last_bin_commit','')) is not None,'last_publication')
    return True


def validate_fence(fence,prior_record):
    need(fence.get('kind')==KIND and fence.get('finished') is True and fence.get('complete') is True,'fence_complete')
    need(fence.get('predecessor')==prior_record and q.reference(prior_record),'fenced_predecessor_bytes')
    for key in ('models_stopped','native_repeated','old_result_modified','dispatch_tickets_modified','claims_modified'):
        need(fence.get(key) is False,'fence_changed_'+key)
    for key in ('same_process_handle_used','no_worker_children_verified','console_closed_naturally',
                'original_files_preserved','last_bin_ref_preserved'):
        need(fence.get(key) is True,'fence_missing_'+key)
    proof=fence.get('retained_process_proof');need(type(proof) is dict and proof.get('pid')==PID,'fence_exact_pid')
    identity=proof.get('identity');times=proof.get('same_handle_exit_times')
    need(type(identity) is dict and identity.get('creation_filetime')==CREATION and type(times) is dict and
        times.get('creation_filetime')==CREATION and type(times.get('exit_filetime')) is str and
        times['exit_filetime'].isdigit() and int(times['exit_filetime'])>int(CREATION),'same_handle_exit')
    need(proof.get('same_process_handle_used') is True and proof.get('no_worker_children_verified') is True and
        proof.get('console_closed_naturally') is True and proof.get('controlled_exit_code')==9002,'actual_fence_scope')
    for key in ('tickets_inventory','claims_inventory','process_image'):
        need(q.reference(fence.get(key)),'fence_reference_'+key)
    return True


def adopt(plan,prior,completed,recovered,recovered_job,*,producer,prior_record,fence,fence_record,recovered_record):
    ready(plan,prior,completed,recovered,recovered_job);validate_fence(fence,prior_record)
    need(q.reference(fence_record) and q.reference(recovered_record),'actual_admission_records')
    need(type(producer) is str and re.fullmatch('[0-9a-f]{40}',producer) is not None and producer!=PREVIOUS,'new_producer')
    state=copy.deepcopy(prior);row=next(row for row in state['groups'] if row['group_ordinal']==10)
    previous=copy.deepcopy(row)
    row.update(phase='complete',finalizer=copy.deepcopy(recovered_record),finalizer_owned_job=copy.deepcopy(recovered_job),
        reader_recovery_predecessor_row=previous,closed_reader_recovery_only=True)
    state.update(authority_implementation_commit=producer,predecessor_authority_implementation=PREVIOUS,
        predecessor=copy.deepcopy(prior_record),closed_reader_successor_fence=copy.deepcopy(fence_record),
        closed_reader_recovery_only=True,original_observation_deadline_preserved=True,
        original_reader_error_preserved=True,reader_jobs={})
    q.validate_rows(plan,state['groups'])
    return state
