"""Adopt a fenced execution queue without promoting its scientific outcomes."""
import copy,re
import peer_main_pipeline_queue as q

PREVIOUS='23eb8c3bd86a2ba7d3d4e65f1834786e20a3d431'
QUEUE='174170e8c61427766897a4c3b658dc0b8ef3a3a1'
KIND='axone_peer_main_technical_queue_handoff'

def need(value,reason):q.need(value,'successor_'+reason)

def normalized(path):return str(path).replace('\\','/').rstrip('/')

def native_barriers_closed(node,owners):
    if node!='AQUA3060':return True
    return (type(owners)is list and len(owners)==2 and all(type(owner)is dict and owner.get('finished')is True and
        type(owner.get('native_owned_job'))is dict and owner['native_owned_job'].get('all_processes_closed')is True for owner in owners))

def predecessor_ready(plan,prior,completed):
    need(prior.get('kind')=='axone_peer_main_dynamic_queue'and prior.get('queue_source_commit')==QUEUE and
        prior.get('scientific_producer_root')==q.SCIENCE_PRODUCER and prior.get('compiled_root_commit')==q.p.ROOT and
        prior.get('authority_implementation_commit')==PREVIOUS,'original_authority')
    need(prior.get('finished')is False and prior.get('complete')is False and
        all(prior.get(k)is False for k in ('models_executed_by_authority','training_repeated','original_g00_repeated'))and
        prior.get('maximum_nodes')==3 and prior.get('maximum_readers')==2,'original_scope')
    rows=prior['groups'];q.validate_rows(plan,rows)
    need(all(row['phase']in ('complete','review','bootstrap','published')for row in rows),'live_numeric_reader')
    need([row['group_ordinal']for row in rows if row['phase']=='review']==[6],'unresolved_review_other_than_g06')
    closed={row['group_ordinal']:row for row in rows if row['phase']=='complete'}
    need(type(completed)is dict and set(completed)==set(closed),'every_completed_group_document')
    for group,row in closed.items():
        need(q.reference(row.get('finalizer')),'completed_group_reference')
        q.reader_closed(plan,group,row['execution_node'],completed[group],row['finalizer_owned_job'])
    cached=prior.get('reader_jobs');need(type(cached)is dict,'reader_cache')
    for group,entry in cached.items():
        need(type(group)is str and group.isdigit()and int(group)in closed and type(entry)is dict,'unclosed_cached_reader')
        need(normalized(entry.get('finalizer_output',''))+'/result.json'==normalized(closed[int(group)]['finalizer']['path']),
            'cached_reader_identity')
    need(re.fullmatch('[0-9a-f]{40}',prior.get('last_bin_commit',''))is not None,'last_publication')
    return True

def validate_fence(fence):
    need(fence.get('kind')==KIND and fence.get('finished')is True and fence.get('complete')is True,'fence_not_closed')
    for key in ('models_stopped','Native_repeated','old_result_modified','dispatch_tickets_modified','claims_modified'):
        need(fence.get(key)is False,'fence_changed_'+key)
    for key in ('old_authority_stopped','same_process_handle_used','no_worker_children_verified',
                'console_closed_naturally','original_files_preserved','last_bin_ref_preserved'):
        need(fence.get(key)is True,'fence_missing_'+key)
    target=fence.get('target');need(type(target)is dict and type(target.get('pid'))is int and target['pid']==5304,'fence_target')
    need(target.get('expected_creation_unix_ms')==1796528843414,'fence_creation')
    console=fence.get('console_identity')
    need(fence.get('console_pid')==6772 and type(console)is dict and type(console.get('creation_filetime'))is str and
        console['creation_filetime'].isdigit()and int(console['creation_filetime'])//10000-11644473600000==1796528843468,'fence_console')
    identity=target.get('identity');times=target.get('same_handle_exit_times')
    need(type(identity)is dict and type(times)is dict and type(identity.get('creation_filetime'))is str and
        identity['creation_filetime'].isdigit()and times.get('creation_filetime')==identity['creation_filetime']and
        type(times.get('exit_filetime'))is str and times['exit_filetime'].isdigit()and
        int(times['exit_filetime'])>int(times['creation_filetime'])and
        int(identity['creation_filetime'])//10000-11644473600000==target['expected_creation_unix_ms'],'fence_same_handle_exit')
    for key in ('predecessor','tickets_inventory','claims_inventory','process_image'):
        need(q.reference(fence.get(key)),'fence_reference_'+key)
    return True

def adopt(plan,prior,completed,closure,closure_job,*,producer,prior_record,fence,fence_record,closure_record):
    predecessor_ready(plan,prior,completed);validate_fence(fence)
    need(all(q.reference(r)for r in (prior_record,fence_record,closure_record)),'actual_input_records')
    need(fence['predecessor']==prior_record,'fenced_predecessor_bytes')
    need(type(producer)is str and re.fullmatch('[0-9a-f]{40}',producer)is not None and producer!=PREVIOUS,'new_producer')
    old_row=next(row for row in prior['groups']if row['group_ordinal']==6)
    need(old_row['execution_node']=='AQUA3060','g06_executor_changed')
    q.technical_closed(plan,6,old_row['execution_node'],closure,closure_job)
    state=copy.deepcopy(prior)
    row=next(row for row in state['groups']if row['group_ordinal']==6)
    row.update(phase='technical_closed',technical_closure_reference=copy.deepcopy(closure_record),
        technical_closure_evidence=copy.deepcopy(closure),technical_closure_owned_job=copy.deepcopy(closure_job))
    state.update(authority_implementation_commit=producer,reader_jobs={},execution_complete=False,
        technical_outcomes_preserved=True,scientific_matrix_complete=False,native_retries_allowed=False,
        predecessor_authority_implementation=PREVIOUS,predecessor=copy.deepcopy(prior_record),
        predecessor_authority_provenance=copy.deepcopy(prior.get('predecessor')),
        successor_fence=copy.deepcopy(fence_record),technical_queue_handoff_only=True,
        full_numeric_reading_still_required_for_every_group=True)
    q.validate_rows(plan,state['groups'])
    return state
