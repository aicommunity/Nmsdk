"""First executions of the 250 unstarted P6 cases, preserving the failed g00."""
from copy import deepcopy
import hashlib,json,re
from pathlib import Path
ROOT='b80d969ba8fdd93227673bb6a48047aa28b70c42'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
PREFIX='P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/'
PROFILE='P6-main-unstarted-three-node-v1'
NODES=('AQUA3060','RYZEN7-5825U','MINIPC')
PRODUCERS=('Run-AxonePeerMainEvaluationWorker.py','peer_main_evaluation.py','peer_main_group_admission.py',
    'qualified_axone_runtime.py','node_archive_drive.py','shared_archive_reader.py','Seal-Server15Attempt.py',
    'Run-AxonePeerMainEvaluationGroup.py','peer_main_transport_audit.py','Read-Server15PeerMainPublication.py')

def need(v,reason):
    if not v:raise ValueError('peer_main_evaluation_'+reason)

def review_valid(review,first_ids):
    need(review.get('kind')=='axone_main_p6_closed_timeout_technical_review'and type(review.get('schema_version'))is int and
        review['schema_version']==1 and review.get('complete')is True and review.get('original_runtime_root')=='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'and
        review.get('original_first_group_ids')==first_ids,'typed_closed_timeout_review')
    need(all(review.get(k)is False for k in ('first_group_scientific_evaluation_complete','first_group_success_review_issued',
        'remaining_groups_execution_authorized','missing_window_execution_authorized','new_training_authorized'))and
        all(review.get(k)is True for k in ('original_native_provenance_unknown','original_failures_preserved','remaining_conditions_eligible_for_separate_admission'))and
        review.get('retained_windows')==2283 and review.get('missing_windows')==547,'closed_review_does_not_authorize_or_promote')

def original_plan_valid(original):
    need(original.get('kind')=='axone_main_evaluation_matrix_plan'and original.get('condition_count')==260 and
        original.get('group_count')==26 and original.get('first_group_review_required')is True,'original_plan')
    groups=original['groups'];need(len(groups)==26 and [r['ordinal']for r in groups]==list(range(26))and
        all(len(r['condition_ids'])==10 for r in groups),'original_26_groups')
    ids=[i for r in groups for i in r['condition_ids']]
    need(len(ids)==len(set(ids))==260 and ids==sorted(ids)and all(type(i)is str and re.fullmatch('[a-z][a-z0-9_]{1,159}',i)for i in ids),'original_260_order')
    return groups

def declaration(original,review):
    groups=original_plan_valid(original);review_valid(review,groups[0]['condition_ids'])
    return dict(kind='axone_peer_main_first_execution_plan',schema_version=1,protocol_id=PROFILE,compiled_root_commit=ROOT,
        runtime_execution_allowed=False,condition_count=250,group_count=25,maximum_workers_per_node=10,maximum_nodes=3,
        original_first_group_excluded=deepcopy(groups[0]['condition_ids']),original_first_group_scientific_evaluation_complete=False,
        original_runtime_uncertainty_preserved=True,training_repeated=False,native_retries_allowed=False,
        required_review_kind=review['kind'],required_node_qualification='captured_cpp33_and_exact_runtime_one_plus_ten',
        required_exclusive_handoff='old_211_owner_job_and_source_queues_closed',
        groups=[dict(**deepcopy(g),preferred_node=NODES[(g['ordinal']-1)%3])for g in groups[1:]])

def condition(original,record,group,ordinal,review,first_ids,start_state):
    review_valid(review,first_ids)
    need(original['kind']=='axone_main_evaluation_configuration'and original['runtime_execution_allowed']is True and
        original['id']not in first_ids and original['id']in group['condition_ids']and 1<=group['ordinal']<=25 and 10<=ordinal<260,'unstarted_condition_scope')
    need(set(start_state)=={'permanent_claim_exists','native_output_exists','execution_receipt_exists'}and
        all(v is False for v in start_state.values()),'never_started_primary_required')
    limits=deepcopy(original['execution_limits']);need(0<limits['maximum_wall_seconds']<86400 and limits['maximum_memory_bytes']==1024**3,'original_limits')
    proposed=deepcopy(limits);proposed['maximum_wall_seconds']=86400
    return dict(kind='axone_peer_main_first_execution_condition',schema_version=1,protocol_id=PROFILE,id=original['id'],
        compiled_root_commit=ROOT,runtime_profile='main_peers',runtime_execution_allowed=False,ordinal=ordinal,
        group_ordinal=group['ordinal'],preferred_node=NODES[(group['ordinal']-1)%3],expected_test_ids=[PREFIX+original['id']],
        original_configuration_record=deepcopy(record),original_execution_limits=limits,execution_limits=proposed,
        only_execution_limit_change='maximum_wall_seconds',scientific_configuration_modified=False,
        training_binding=deepcopy(original['training_binding']),corpus_record=deepcopy(original['corpus_record']),
        source_condition_record=deepcopy(original['source_condition_record']),frequency_hz=original['frequency_hz'],
        end_tick=original['end_tick'],training_repeated=False,native_retries_allowed=False,
        original_first_group_excluded=True,original_runtime_uncertainty_preserved=True,
        claimed_or_started_state_at_preparation=deepcopy(start_state))

def condition_valid(value,original,record,group,ordinal,review,first_ids):
    need(value==condition(original,record,group,ordinal,review,first_ids,
        dict(permanent_claim_exists=False,native_output_exists=False,execution_receipt_exists=False)),'exact_unstarted_configuration')

def label(ordinal):
    need(type(ordinal)is int and 10<=ordinal<260,'attempt_ordinal')
    return f'peer-main-b80d969b-{ordinal:03d}-01'

def select(plan,state,qualified_nodes):
    """Finite proposals. Actual claims, closed handoff and tickets come later."""
    need(plan['kind']=='axone_peer_main_first_execution_plan'and plan['compiled_root_commit']==ROOT and
        plan['runtime_execution_allowed']is False and plan['group_count']==25 and len(plan['groups'])==25,'finite_plan')
    need(set(state)=={'exclusive_handoff_verified','busy_nodes','groups'}and state['exclusive_handoff_verified']is True,'exclusive_handoff_required')
    need(set(qualified_nodes)<=set(NODES)and all(v is True for v in qualified_nodes.values()),'qualified_nodes')
    need(set(state['groups'])=={str(i)for i in range(1,26)}and len(set(state['busy_nodes']))==len(state['busy_nodes'])and
        set(state['busy_nodes'])<=set(NODES),'complete_group_states')
    result=[];busy=set(state['busy_nodes'])
    for row in plan['groups']:
        status=state['groups'][str(row['ordinal'])]
        need(status in ('not_started','claimed','running','closed','failed','indeterminate'),'group_state')
        if status!='not_started':continue
        node=row['preferred_node']
        if qualified_nodes.get(node)is not True or node in busy:continue
        result.append(dict(group_ordinal=row['ordinal'],execution_node=node,condition_ids=deepcopy(row['condition_ids']),execution_authorized=False));busy.add(node)
    return result

def reference_record(raw,path):
    raw=raw.replace(b'\r\n',b'\n');return dict(workspace_path=path,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())

def contract_valid(value,original,declaration,review,first_ids):
    need(value.get('kind')=='axone_peer_main_native_contract'and type(value.get('schema_version'))is int and value['schema_version']==1 and
        value.get('compiled_root_commit')==ROOT and value.get('runtime_profile')=='main_peers'and value.get('protocol_id')==PROFILE and
        value.get('execution_node')in NODES,'native_contract_scope')
    review_valid(review,first_ids);case=original['id'];ordinal=declaration['ordinal']
    need(case not in first_ids and value['case_id']==declaration['id']==case and value['attempt_id']==label(ordinal)and
        value['expected_test_ids']==[PREFIX+case]and value['execution_limits']==declaration['execution_limits']and
        value['condition_record']==declaration['original_configuration_record']and value['training_binding']==original['training_binding'],'native_exact_case')
    need(declaration['kind']=='axone_peer_main_first_execution_condition'and declaration['runtime_execution_allowed']is False and
        declaration['scientific_configuration_modified']is False and declaration['original_execution_limits']==original['execution_limits']and
        declaration['corpus_record']==original['corpus_record']and declaration['source_condition_record']==original['source_condition_record'],'native_immutable_science')
    limits=deepcopy(original['execution_limits']);limits['maximum_wall_seconds']=86400
    need(value['execution_limits']==limits and limits['maximum_memory_bytes']==1024**3 and
        value['training_repeated']is False and value['native_retries_allowed']is False and value['maximum_parallel_native_workers']==10,'native_only_wall_change')
    need(re.fullmatch('[0-9a-f]{40}',value['producer_root_commit'])and re.fullmatch('[0-9a-f]{64}',value['runtime_fingerprint']),'native_producer_runtime')
    records=value['producer_records'];need(len(records)==len(PRODUCERS)and {r['workspace_path']for r in records}==
        {'Scripts/StructTrain/AxoneTimeLearner/'+name for name in PRODUCERS},'native_exact_producers')
    for r in records:need(type(r['canonical_lf_bytes'])is int and r['canonical_lf_bytes']>0 and re.fullmatch('[0-9a-f]{64}',r['canonical_lf_sha256']),'native_producer_record')

def publication_valid(receipt,index,index_record):
    need(receipt.get('kind')=='axone_peer_main_configuration_git_publication'and type(receipt.get('schema_version'))is int and receipt['schema_version']==1 and
        receipt.get('complete')is True and receipt.get('models_executed')is False and re.fullmatch('[0-9a-f]{40}',receipt.get('bin_commit','')),'configuration_publication_kind')
    need(receipt['group_ordinal']==index['group_ordinal']and receipt['execution_node']==index['execution_node']and
        receipt['producer_root_commit']==index['producer_root_commit']and receipt['index_record']==index_record,'configuration_publication_identity')
    expected={r['filename']:{k:r[k]for k in('bytes','sha256')}for r in index['contracts']}
    need(receipt['configuration_records']==expected and receipt['verified_configuration_count']==11,'configuration_publication_exact_inventory')

