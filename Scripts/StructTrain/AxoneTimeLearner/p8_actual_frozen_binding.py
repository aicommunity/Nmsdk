"""Pure construction of actual frozen-Evaluation bindings, including queued200.

Only immutable, externally authenticated startup bytes may be supplied. This
module never observes or creates processes, runs models, or claims liveness.
Existing620 bindings remain immutable; consumers must separately admit any
new produced binding before archive/reading. A declaration without actual
startup receipts cannot produce an execution identity.
"""
import hashlib
import json
from pathlib import Path

C=Path(r'C:\Projects\nmsdk-axone-control')
DOC='Docs/StructTrain/AxoneTimeLearner/Attempts/'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-frozen-evaluation-v1/'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificEvaluation.ImportsFrozenModelAndCapturesDeclaredPhases'

def need(value,reason):
    if not value:raise ValueError('p8_actual_frozen_binding_'+reason)

def record(value):return dict(bytes=len(value),sha256=hashlib.sha256(value).hexdigest())

def build(definitions,raw,*,outstanding_unstarted_spans_ms):
    need(type(definitions) is list and 1<=len(definitions)<=3,'finite_actual_case_declarations')
    spans=[d['span_ms'] for d in definitions]
    need(len(set(spans))==len(spans) and set(spans)<=set((50,100,200)),'unique_declared_supported_spans')
    need(type(outstanding_unstarted_spans_ms) is list and
         outstanding_unstarted_spans_ms==sorted(set(outstanding_unstarted_spans_ms)) and
         set(outstanding_unstarted_spans_ms)<=set((50,100,200))-set(spans),'distinct_unstarted_spans')
    for d in definitions:
        need((d['span_ms'],d['stage'],d['node']) in ((50,616,'AQUA3060'),(100,619,'MINIPC'),(200,616,'AQUA3060')),
             'actual_declared_node_and_queue')
        need(all(type(d[k]) is str and len(d[k])==40 and set(d[k])<=set('0123456789abcdef')
                 for k in ('source_root','source_bin')),'full_source_commit_identities')
    nodes={};cases={}
    for definition in definitions:
        span,stage,node=(definition[k] for k in ('span_ms','stage','node'))
        case=f'p8eval_span{span}_r01_same_o7_uniform_managed_seq'
        attempt=f'p8-evaluation613-n{15 if node=="AQUA3060" else 8}-span{span}-r01-seq-01'
        prefix=DOC+(f'p8-frozen-evaluation{stage}-span200-startup-01/' if span==200 else f'p8-frozen-evaluation{stage}-startup-01/')
        inventory=json.loads(raw(prefix+'raw-inventory.json'))
        need(type(inventory) is list and 1<=len(inventory)<=64,'bounded_original_startup_inventory')
        rows={r['name']:r for r in inventory};need(len(rows)==len(inventory),'unique_startup_members')
        loaded={}
        for name,row in rows.items():
            loaded[name]=raw(prefix+name)
            need(record(loaded[name])=={k:row[k] for k in ('bytes','sha256')},'exact_original_startup_member_'+name)
        source=json.loads(loaded['source/source.json'])
        need(source['root_commit']==definition['source_root'] and source['bin_commit']==definition['source_bin'] and
            len(source['files'])==14,'specific_actual_execution_source')
        source_policy=json.loads(loaded['source/protocol.json'])
        need(source_policy['stage']==stage and source_policy['node']==node and source_policy['mode']=='dispatch' and
            source_policy['Native_allowed'] is True and source_policy['Train_allowed'] is source_policy['Cal_allowed'] is False,
            'frozen_Evaluation_role_not_TrainCal')
        aggregate=json.loads(loaded['aggregate/aggregate-preflight.json'])
        parent_id=json.loads(loaded['aggregate/owned-job/owned-process.json'])
        parent_request=json.loads(loaded['aggregate/owned-job/request.json'])
        observation=aggregate['current_owned_aggregate']
        need(observation['identity']==parent_id and observation['actual_named_Job_membership'] is True and
            observation['kernel_limits']['memory_bytes']==8*1024**3 and observation['kernel_limits']['maximum_processes']==64 and
            parent_request['maximum_wall_seconds']==(342600 if node=='AQUA3060' else 172200),
            'actual_original_aggregate_before_child')
        parent_origin=str(C/f'p8-peer{stage}-{node.lower()}-01')
        parent_files={'aggregate-preflight.json':record(loaded['aggregate/aggregate-preflight.json'])}
        for name in ('owned-process.json','request.json','limits-before-exec.json'):
            parent_files['owned-job/'+name]=record(loaded['aggregate/owned-job/'+name])
        nodes[node]=dict(parent_origin=parent_origin,parent_identity=parent_id,
            parent_files=parent_files,parent_limits=source_policy['limits'],source=source,
            source_context_records={name:record(loaded['source/'+name]) for name in
                ('source.json','protocol.json','source-packet-verification.json')},
            aggregate_original_observation=observation)
        cp='cases/'+attempt+'/'
        case_members={name[len(cp):]:value for name,value in loaded.items() if name.startswith(cp)}
        first=json.loads(case_members['first-native-claim.json'])
        owner=json.loads(case_members['owned-job/owned-process.json'])
        native=json.loads(case_members['native-gate/process/owned-process.json'])
        launch=json.loads(case_members['case-launch.json'])
        gate=json.loads(case_members['gate-specification.json'])
        admission_raw=raw(CONFIG+case+'.json');admission=json.loads(admission_raw)
        need(first['kind']=='axone_P8_frozen_Evaluation_first_physical_claim' and first['schema_version']==2 and
            first['case_id']==case and first['attempt_id']==attempt and first['producer_root']==source['root_commit'] and
            first['producer_bin']==source['bin_commit'] and first['physical_execution_sha256']==admission['physical_execution_sha256'] and
            first['runtime_fingerprint']==native['runtime_fingerprint']==FP and
            first['original_coordinator']['identity']==owner and first['execution_node']==node,'exact_original_child_and_Native')
        need(first['capacity_admission']==admission['central_capacity_admission'] and
            first['original_parent_inputs']==admission['data_inputs'] and
            first['accepted_parent_scope']==admission['accepted_parent_scope'] and
            first['data_inputs']==gate['data_inputs'] and len(gate['data_inputs'])==5 and
            gate['expected_test_ids']==[ID] and gate['maximum_wall_seconds']==159600,'original_five_input_gate_and_ticket')
        need(json.loads(case_members['accepted-admission.json'])==admission,'same_exact_admission_semantics')
        origin=launch['primary']
        need(Path(origin).name==attempt and launch['source_root']==source['root_commit'] and launch['source_bin']==source['bin_commit'] and
            launch['case_id']==case and first['aggregate_cohort_binding']==launch['aggregate_binding'] and
            launch['aggregate_binding']['path']==str(Path(parent_origin)/'aggregate-preflight.json') and
            {k:launch['aggregate_binding'][k] for k in ('bytes','sha256')}==parent_files['aggregate-preflight.json'],
            'bound_original_primary_and_parent')
        observed=json.loads(loaded['observed-running.json'])
        need(observed['node']==node and observed['stage']==stage and observed['scientific_completion_attested'] is False and
            any(a['pid']==native['pid'] and a['creation_filetime']==native['creation_filetime'] and a['live_now'] is True
                for a in observed['actors']),'actual_historical_Native_start_not_current_liveness_claim')
        cases[attempt]=dict(case_id=case,attempt_id=attempt,span_ms=span,execution_node=node,
            source_root=source['root_commit'],source_bin=source['bin_commit'],origin_primary=origin,
            owner_identity=owner,native_identity=native,physical_execution_sha256=first['physical_execution_sha256'],
            admission=admission,admission_Git_record=record(admission_raw),
            frozen_records={name:record(value) for name,value in case_members.items()},
            startup_observation_record=record(loaded['observed-running.json']))

    need(len(cases)==len(definitions),'every_actual_started_case_bound')
    return dict(kind='axone_P8_frozen_Evaluation_execution_bindings',schema_version=1,
                nodes=nodes,cases=cases,models_executed=False,new_claims_created=False,new_reservations_created=False,
                scientific_completion_attested=False,outstanding_unstarted_spans_ms=outstanding_unstarted_spans_ms)