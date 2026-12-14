"""Bind only the two actually started frozen Evaluations to Git startup bytes.

No live-data processing, model, reservation, claim or simulator. The third
declared Evaluation (200ms) needs its own binding after an actual start.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
OWN=C/'p8-peer620-source-01'
spec=importlib.util.spec_from_file_location('P8_binding620_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_frozen_Evaluation_startup_binding' and P['schema_version']==1 and
    P['node']=='AQUA3060' and P['spans_ms']==[50,100] and P['outstanding_unstarted_spans_ms']==[200] and
    P['Native_allowed'] is P['models_allowed'] is P['new_claims_allowed'] is P['new_tickets_allowed'] is False and
    P['limits']==dict(memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600),'binding620_finite_scope')
ctx=support.PeerControl(620,Path(__file__),P,source_files=4)
DOC='Docs/StructTrain/AxoneTimeLearner/Attempts/'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-frozen-evaluation-v1/'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificEvaluation.ImportsFrozenModelAndCapturesDeclaredPhases'


def need(condition,reason):
    if not condition:raise ValueError('p8_binding620_'+reason)


def record(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def worker():
    result=dict(complete=False,finished=False,models_executed=False,new_claims_created=False,
        new_reservations_created=False,scientific_completion_attested=False)
    try:
        own,_=ctx.declaration();nodes={};cases={}
        def raw(path):return ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
        for definition in P['source_cases']:
            span,stage,node=(definition[k] for k in ('span_ms','stage','node'))
            case=f'p8eval_span{span}_r01_same_o7_uniform_managed_seq'
            attempt=f'p8-evaluation613-n{15 if node=="AQUA3060" else 8}-span{span}-r01-seq-01'
            prefix=DOC+f'p8-frozen-evaluation{stage}-startup-01/'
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
        need(len(cases)==len(nodes)==2,'two_started_independent_cases_only')
        binding=dict(kind='axone_P8_frozen_Evaluation_execution_bindings',schema_version=1,
            nodes=nodes,cases=cases,models_executed=False,new_claims_created=False,new_reservations_created=False,
            scientific_completion_attested=False,outstanding_unstarted_spans_ms=[200])
        output=support.save(ctx.out/'frozen-evaluation-bindings.json',binding)
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],binding=output,
            cases=2,source_inventory_members_verified=sum(len(c['frozen_records']) for c in cases.values()),
            unstarted200_owner_invented=False)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
