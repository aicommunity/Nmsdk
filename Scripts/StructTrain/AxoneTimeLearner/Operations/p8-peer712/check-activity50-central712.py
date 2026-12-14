"""Read back two original691 activity50 allocations; no new ticket or claim."""
import copy
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer712-source-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_activity_case_execution as execution
import p8_activity_semantics as science
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_original_activity50_central_readback' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','new_reservations_allowed',
        'claims_change_allowed','scientific_dispatch_admitted')),'central_read_only_preparation')
ctx=support.PeerControl(712,Path(__file__),P,source_files=6)
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'
CASES=[f'p8s_span50_r01_same_o7_uniform_activity_{method}_seq' for method in ('plastic','frozen')]


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_reservations_created=False,
        claims_changed=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration()
        def raw(path):return ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
        for name in ('verification.json','owner.json'):
            path=C/'p8-peer692-aqua3060-01'/name
            support.need(path.read_bytes()==raw(RAW+'p8-activity692/'+name),'exact_closed692_readback')
        prior=support.read(C/'p8-peer692-aqua3060-01/verification.json')
        support.need(prior['complete'] is prior['all20_exact_Git_configurations_verified'] is
            prior['all20_active_reservations_verified'] is True and
            support.natural(support.read(C/'p8-peer692-aqua3060-01/owner.json')),'actual_all20_admission_qualification')
        queue=json.loads(raw(BASE+'operations-v1/activity20-queue-v1.json'))
        support.need(queue['kind']=='axone_P8_prespecified_activity20_queue' and len(queue['cases'])==20,'original_prespecified_queue')
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        pool=DiskCapacity(C/'p8-activity691-capacity-v1');rows=[];images=[];faults=[]
        for case in CASES:
            row=next(r for r in queue['cases'] if r['case_id']==case)
            admission_path=RAW+'p8-activity691/cases/'+case+'/admission.json'
            admission_raw=raw(admission_path);a=json.loads(admission_raw)
            source_raw=raw(row['source']['workspace_path']);source=science.validate_source(row,source_raw)
            configuration_raw=raw(a['generated_config_workspace_path'])
            execution.validate_case(row,source_raw,configuration_raw,a,node='MINIPC')
            support.need(a['span_ms']==50 and a['initial']=='uniform' and a['method'] in ('activity_plastic','activity_frozen') and
                not Path(a['first_claim']).parent.exists(),'both_original_unstarted50_activity_conditions')
            ticket=a['central_capacity_admission']['ticket']
            active=pool.admit(a['capacity_ticket']['path'],case_id=case,root_commit=ticket['root_commit'],
                storage_id=ticket['storage_id'],minimum_bytes=8*execution.GIB)
            support.need(all(active[k]==a['central_capacity_admission'][k] for k in ('ticket','ticket_record')),
                'same_original691_ticket_not_a_replacement')
            with pool.transaction() as db:
                allocation=db.execute('SELECT state,case_id,attempt_id FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
                support.need(allocation is not None and allocation['state']=='reserved' and allocation['case_id']==case and
                    allocation['attempt_id']==a['attempt_id'],'actual_reserved_original_allocation')
            support.need(support.record(a['receiver_reference']['path'])==
                {k:a['receiver_reference'][k] for k in ('bytes','sha256')},'same_receiver_reference')
            images.append(json.dumps(science.scientific_pair_image(source),sort_keys=True,separators=(',',':'),allow_nan=False))
            for key,bad in [('execution_node','AQUA3060'),('span_ms',25),('first_claim_consumed',True)]:
                changed=copy.deepcopy(a);changed[key]=bad
                try:
                    execution.validate_case(row,source_raw,configuration_raw,changed,node='MINIPC')
                    support.need(changed['span_ms']==50,'declared_span50')
                except ValueError:faults.append(case+':'+key)
                else:raise ValueError('bad_original50_admission_accepted_'+key)
            rows.append(dict(queue_row=row,admission=a,actual_active_admission=active,allocation_state='reserved',
                exact_admission_record=dict(workspace_path=admission_path,bytes=len(admission_raw),sha256=science.hashlib.sha256(admission_raw).hexdigest()),
                source_record=row['source'],configuration_workspace_path=a['generated_config_workspace_path'],
                configuration_record=dict(bytes=len(configuration_raw),sha256=science.hashlib.sha256(configuration_raw).hexdigest()),
                permanent_claim_absent=True))
        support.need(images[0]==images[1],'exact_paired_physics_inputs_Cal_Test_except_plasticity')
        manifest=support.read(D/'Reviews/p8-longwall-runtime519-01/runtime.json');verify_runtime(manifest)
        support.need(manifest['runtime_fingerprint']==execution.FP and source_closure(support.SDK)==manifest['source_closure'],
            'unchanged_central_c1_runtime')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            execution_node='MINIPC',cases=rows,pair_physics_and_inputs_identical=True,
            actual_metadata_faults_rejected=faults,receiver_reference_unchanged=True,
            central_registry=str(pool.directory),central_disk_identity=support.ref(D/'archive.root.json'),
            peer_local_runtime_Y_mapping_and_resources_still_required=True,
            existing_executor_is_server15_specific=True,peer_execution_adapter_still_required=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
