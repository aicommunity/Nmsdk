"""Finite scheduling of unchanged P6 groups; this module launches no processes."""
from __future__ import annotations
from copy import deepcopy
import hashlib
import re

ROOT='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
RUNTIME='30ee8b560b033a07a49e1c2694d012b8088a516f77fb18b5d4857864951676dc'
NODES=('AQUA3060','RYZEN7-5825U','MINIPC')
PROFILE='main_evaluation_three_node_immutable_conditions_v1'
STATES={'not_started','claimed','running','closed','failed','indeterminate'}

def need(value,reason):
    if not value:raise ValueError('distributed_main_evaluation_'+reason)

def declaration(original):
    need(original.get('kind')=='axone_main_evaluation_matrix_plan'and
        original.get('group_count')==26 and original.get('condition_count')==260 and
        original.get('first_group_review_required')is True,'original_plan')
    groups=deepcopy(original['groups'])
    need([g.get('ordinal')for g in groups]==list(range(26))and
        all(len(g.get('condition_ids',[]))==10 for g in groups),'original_groups')
    ids=[c for g in groups for c in g['condition_ids']]
    need(len(set(ids))==260 and all(type(c)is str and re.fullmatch('[A-Za-z0-9_-]{1,160}',c)for c in ids),'unique_conditions')
    return dict(kind='axone_distributed_main_evaluation_assignment_plan',schema_version=1,
        compiled_root_commit=ROOT,runtime_fingerprint=RUNTIME,execution_profile=PROFILE,
        runtime_execution_allowed=False,distributed_dispatch_implemented=False,
        first_group_ordinal=0,first_group_review_required=True,legacy_waiter_handoff_required=True,
        maximum_nodes=3,maximum_native_workers_per_node=10,maximum_reader_workers_on_authority=1,
        archive_authority='AQUA3060',sqlite_access_nodes=['AQUA3060'],
        scientific_conditions_modified=False,training_repeated=False,native_retries_allowed=False,
        node_order=list(NODES),groups=[dict(**g,preferred_node=NODES[(g['ordinal']-1)%3])for g in groups[1:]],
        original_first_group=groups[0])

def validate(value,original):
    need(type(value)is dict and value==declaration(original),'exact_assignment_plan')
    return value['groups']

def proof(value,kind):
    need(type(value)is dict and set(value)=={'kind','bytes','sha256','complete'}and value['kind']==kind and
        type(value['bytes'])is int and value['bytes']>0 and value['complete']is True and
        type(value['sha256'])is str and re.fullmatch('[0-9a-f]{64}',value['sha256']),'verified_proof_'+kind)

def select(value,original,state,qualified_nodes):
    """Return proposals only after verified evidence and exclusive handoff.

    The authority must verify these proof digests against sealed evidence and
    acquire each unchanged permanent claim atomically before issuing tickets.
    No proposal, including one returned here, is an execution authorization.
    """
    groups=validate(value,original)
    need(type(state)is dict and set(state)=={'first_group_review','legacy_waiter_handoff','groups','busy_nodes'},'state_schema')
    proof(state['first_group_review'],'closed_first_group_and_ten_independent_readers')
    proof(state['legacy_waiter_handoff'],'closed_idle_legacy_waiter_exclusive_handoff')
    need(type(qualified_nodes)is dict and set(qualified_nodes)<=set(NODES),'known_nodes')
    for node,p in qualified_nodes.items():
        proof(p,'exact_runtime_single_and_ten_worker_acceptance')
    rows=state['groups'];need(type(rows)is dict and set(rows)=={str(i)for i in range(1,26)},'all_remaining_group_states')
    busy=state['busy_nodes'];need(type(busy)is list and len(set(busy))==len(busy)and set(busy)<=set(NODES),'busy_nodes')
    result=[]
    for g in groups:
        row=rows[str(g['ordinal'])]
        need(type(row)is dict and set(row)=={'status','claimed_condition_ids','execution_node'},'group_state_schema')
        need(row['status']in STATES and type(row['claimed_condition_ids'])is list and
            len(set(row['claimed_condition_ids']))==len(row['claimed_condition_ids'])and
            set(row['claimed_condition_ids'])<=set(g['condition_ids']),'group_state_scope')
        need(row['execution_node']is None or row['execution_node']in NODES,'group_execution_node')
        if row['status']=='not_started':
            need(not row['claimed_condition_ids']and row['execution_node']is None,'unstarted_group_has_permanent_claim')
        else:
            need(bool(row['claimed_condition_ids'])and row['execution_node']in NODES,'owned_group_without_claim_or_node')
            if row['status']in('claimed','running','indeterminate'):
                need(row['execution_node']in busy,'owned_group_node_not_busy')
            continue
        node=g['preferred_node']
        if node not in qualified_nodes or node in busy:continue
        # Atomic claims, capacity and live Job binding are a later operation.
        result.append(dict(group_ordinal=g['ordinal'],execution_node=node,
            condition_ids=deepcopy(g['condition_ids']),execution_authorized=False,
            compiled_root_commit=ROOT,runtime_fingerprint=RUNTIME))
        busy=[*busy,node]
    return result

def canonical_record(raw):
    raw=raw.replace(b'\r\n',b'\n')
    return dict(canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())
