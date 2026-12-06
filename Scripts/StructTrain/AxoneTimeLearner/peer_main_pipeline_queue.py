"""Finite scheduling of the same25 ten-case groups, excluding the old g00."""
import copy,re
import peer_main_evaluation as p
NODES={'AQUA3060':'n15','MINIPC':'n08','RYZEN7-5825U':'n14'}
INITIAL={1:'RYZEN7-5825U',2:'MINIPC',3:'AQUA3060'}
SCIENCE_PRODUCER='2d04f864c50668c291dc60a165a0fe94d2f7835a'

def need(value,reason):p.need(value,'queue_'+reason)

def declaration(original):
    groups=p.original_plan_valid(original)
    return dict(kind='axone_peer_main_dynamic_queue_plan',schema_version=1,compiled_root_commit=p.ROOT,
        scientific_producer_root=SCIENCE_PRODUCER,condition_count=250,group_count=25,maximum_workers_per_node=10,
        maximum_nodes=3,original_first_group_excluded=copy.deepcopy(groups[0]['condition_ids']),
        original_g00_repeated=False,training_repeated=False,native_retries_allowed=False,
        groups=[dict(group_ordinal=g['ordinal'],condition_ids=copy.deepcopy(g['condition_ids']),
            initial_node=INITIAL.get(g['ordinal']))for g in groups[1:]])

def natural(job):
    return job.get('execution')=='completed'and job.get('validity')=='valid'and type(job.get('returncode'))is int and job['returncode']==0 and job.get('all_processes_closed')is True and job.get('descendants_terminated')is False

def reference(value):
    return type(value)is dict and set(value)=={'path','bytes','sha256'}and type(value['path'])is str and value['path']and type(value['bytes'])is int and value['bytes']>0 and type(value['sha256'])is str and re.fullmatch('[0-9a-f]{64}',value['sha256'])

def transport_released(plan,group,node,value):
    need(type(group)is int and 1<=group<=25 and node in NODES,'transport_release_identity')
    need(value.get('kind')=='axone_peer_main_native_transport_release'and type(value.get('schema_version'))is int and value['schema_version']==1 and
        value.get('complete')is True and value.get('models_executed')is False and value.get('all_owned_native_jobs_closed')is True and
        value.get('compiled_root_commit')==p.ROOT and value.get('scientific_producer_root')==SCIENCE_PRODUCER and
        type(value.get('group_ordinal'))is int and value['group_ordinal']==group and value.get('execution_node')==node and value.get('full_numeric_reading_attested')is False and
        value.get('classification_attested')is False and value.get('training_repeated')is False and value.get('original_g00_repeated')is False,
        'transport_release_scope')
    need(reference(value.get('closed_group_record'))and reference(value.get('published_index_record')),'transport_release_inputs')
    cases=value['cases'];need([v['case_id']for v in cases]==plan['groups'][group-1]['condition_ids'],'transport_release_exact_original_ten')
    for row in cases:
        need(row.get('native_checks_passed')is True and row.get('transport_audit_complete')is True and reference(row.get('transport_audit'))and
            type(row.get('native_pointer'))is dict and set(row['native_pointer'])=={'archive_relative','bytes','sha256'}and
            type(row['native_pointer']['archive_relative'])is str and row['native_pointer']['archive_relative'].startswith('Seals/')and
            row['native_pointer']['archive_relative'].endswith('/pointer.archive.json')and not any(x in row['native_pointer']['archive_relative']for x in('\\',':','..'))and
            type(row['native_pointer']['bytes'])is int and row['native_pointer']['bytes']>0 and
            re.fullmatch('[0-9a-f]{64}',row['native_pointer']['sha256'])and re.fullmatch('[0-9a-f]{64}',row['native_manifest_sha256']),
            'transport_release_every_native_and_audit')
    return True

def compute_open(row):
    return row['phase']not in('complete','review','technical_closed')and 'native_transport_release'not in row

def technical_closed(plan,group,node,value,job):
    import peer_main_technical_closure as technical
    need(natural(job),'technical_closure_owner_not_closed')
    return technical.validate(value,plan,group,node)

def reader_closed(plan,group,node,value,job):
    need(type(group)is int and 1<=group<=25 and node in NODES,'reader_identity')
    need(natural(job),'reader_owner_not_closed')
    need(value.get('kind')=='axone_peer_main_group_finalizer'and value.get('finished')is True and value.get('complete')is True and
        value.get('all_owned_native_jobs_closed')is True and type(value.get('group_ordinal'))is int and value['group_ordinal']==group and value.get('execution_node')==node and
        value.get('models_executed')is False and value.get('training_repeated')is False and value.get('original_g00_repeated')is False,'reader_terminal')
    cases=value['cases'];need([v['case_id']for v in cases]==plan['groups'][group-1]['condition_ids'],'reader_exact_original_ten')
    for row in cases:
        need(all(row.get(k)is True for k in ('native_accounted','transport_audit_complete','reader_complete','native_checks_passed'))and
            natural(row['reader_owned_job']),'reader_every_case_closed')
    # Cal acceptance and TP/FP/FN are outcomes, never scheduling predicates.
    return True

def validate_rows(plan,rows):
    need(plan['kind']=='axone_peer_main_dynamic_queue_plan'and plan['compiled_root_commit']==p.ROOT and
        plan['condition_count']==250 and plan['group_count']==25,'plan_scope')
    ids=[v['group_ordinal']for v in rows];need(len(ids)==len(set(ids))and all(type(i)is int and 1<=i<=25 for i in ids),'unique_nonzero_groups')
    for row in rows:
        group=row['group_ordinal'];node=row['execution_node'];need(node in NODES and row['phase']in('bootstrap','prepared','published','reading','complete','review','technical_closed'),'row_scope')
        if group in INITIAL:need(node==INITIAL[group],'initial_node_changed')
        need(row['condition_ids']==plan['groups'][group-1]['condition_ids'],'same_original_conditions')
        if 'native_transport_release'in row:
            need(reference(row['native_transport_release']),'transport_release_reference')
            transport_released(plan,group,node,row['native_transport_release_evidence'])
        if row['phase']=='technical_closed':
            need(reference(row.get('technical_closure_reference')),'technical_closure_reference')
            technical_closed(plan,group,node,row['technical_closure_evidence'],row['technical_closure_owned_job'])
    for node in NODES:
        own=[v for v in rows if v['execution_node']==node]
        need(sum(compute_open(v)for v in own)<=1,'more_than_one_computing_group_per_node')

def next_assignment(plan,rows,node,available):
    validate_rows(plan,rows);need(node in NODES,'assignment_node')
    own=[v for v in rows if v['execution_node']==node]
    if not own or any(v['phase']=='review'or compute_open(v)for v in own)or available is not True:return None
    used={v['group_ordinal']for v in rows};ordinal=next((i for i in range(4,26)if i not in used),None)
    if ordinal is None:return None
    return dict(group_ordinal=ordinal,execution_node=node,condition_ids=copy.deepcopy(plan['groups'][ordinal-1]['condition_ids']),phase='prepared')

def finished(plan,rows):
    validate_rows(plan,rows)
    return len(rows)==25 and all(v['phase']=='complete'for v in rows)

def execution_finished(plan,rows):
    """All first executions are accounted; full numeric completion is separate."""
    validate_rows(plan,rows)
    return len(rows)==25 and all(v['phase']in('complete','technical_closed')for v in rows)
