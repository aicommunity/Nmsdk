"""Read all original691 admissions and preserve the unstarted activity roster."""
import copy
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
OWN=C/'p8-peer729-source-01'
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-activity691/cases/'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_activity_case_execution as execution
import p8_activity_semantics as science
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_remaining_activity_original691_readback' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','claims_change_allowed','new_reservations_allowed')),
    'read_only_original_admissions_not_dispatch')
ctx=support.PeerControl(729,Path(__file__),P,source_files=6)


def worker():
    value=dict(complete=False,Native_executed=False,models_executed=False,claims_changed=False,
        new_reservations_created=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();cache={}
        def raw(path):
            if path not in cache:cache[path]=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
            return cache[path]
        queue=json.loads(raw(BASE+'operations-v1/activity20-queue-v1.json'))
        science.validate_queue(queue,raw)
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        pool=DiskCapacity(C/'p8-activity691-capacity-v1');remaining=[];consumed=[];by_node={};faults=[]
        for row in queue['cases']:
            case=row['case_id'];a=json.loads(raw(RAW+case+'/admission.json'))
            source=raw(row['source']['workspace_path']);configuration=raw(a['generated_config_workspace_path'])
            actual=execution.validate_case(row,source,configuration,a,node=a['execution_node'])
            ticket=a['central_capacity_admission']['ticket'];ticket_path=Path(a['capacity_ticket']['path'])
            support.need(support.record(ticket_path)=={k:a['capacity_ticket'][k] for k in ('bytes','sha256')} and
                support.read(ticket_path)==ticket,'exact_original691_ticket_file')
            with pool.transaction() as db:
                allocation=db.execute('SELECT state,case_id,attempt_id FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
                support.need(allocation is not None and allocation['case_id']==case and allocation['attempt_id']==a['attempt_id'] and
                    allocation['state'] in ('reserved','committed'),'original_allocation_identity_and_state')
                allocation_state=allocation['state']
            claim=Path(a['first_claim']);claim_exists=claim.parent.exists()
            if claim_exists:
                first=support.read(claim)
                support.need(first['case_id']==case and first['attempt_id']==a['attempt_id'] and
                    first['physical_execution_sha256']==a['physical_execution_sha256'] and
                    first['execution_node']==a['execution_node'],'original_consumed_claim_not_reset')
                consumed.append(dict(case_id=case,attempt_id=a['attempt_id'],allocation_state=allocation_state,
                    permanent_claim=support.ref(claim),scientific_completion_attested=False))
                continue
            support.need(allocation_state=='reserved','unstarted_original_allocation_still_reserved')
            active=pool.admit(ticket_path,case_id=case,root_commit=ticket['root_commit'],
                storage_id=pool.capability['storage_id'],minimum_bytes=8*execution.GIB)
            support.need(all(active[k]==a['central_capacity_admission'][k] for k in ('ticket','ticket_record')) and
                not claim.parent.exists(),'same_original_unconsumed_reservation_after_readback')
            receiver=a['receiver_reference']
            support.need(support.record(receiver['path'])=={k:receiver[k] for k in ('bytes','sha256')},'exact_existing_receiver')
            remaining.append(dict(queue_row=row,admission=a,original_allocation_state=allocation_state,
                source_record=dict(workspace_path=row['source']['workspace_path'],bytes=len(source),
                    sha256=science.hashlib.sha256(source).hexdigest()),
                configuration_record=dict(workspace_path=a['generated_config_workspace_path'],bytes=len(configuration),
                    sha256=science.hashlib.sha256(configuration).hexdigest()),
                permanent_claim_absent=True,scientific_dispatch_admitted=False))
            by_node[a['execution_node']]=by_node.get(a['execution_node'],0)+1
            if not faults:
                for label,edit in [('teacher',lambda x:x['training_binding']['receiver_targets'][0].__setitem__('teacher_enabled',True)),
                    ('frequency',lambda x:x['training_binding'].__setitem__('frequency_hz',10000)),
                    ('target',lambda x:x['training_binding']['receiver_targets'][0].__setitem__('target_sample_id','matrix_1'))]:
                    changed=copy.deepcopy(actual);edit(changed)
                    try:science.validate_runtime_science(row,source,changed)
                    except ValueError:faults.append(label)
                    else:raise ValueError('changed_scientific_condition_accepted_'+label)
        expected={'p8s_span'+str(span)+'_r01_same_o7_uniform_activity_'+method+'_seq'
            for span in (25,50) for method in ('plastic','frozen')}
        support.need({r['case_id'] for r in consumed}==expected and len(remaining)==16,'exact_four_consumed_sixteen_unstarted')
        manifest=dict(kind='axone_P8_remaining_original691_activity_roster',schema_version=1,
            source_root=own['root_commit'],source_bin=own['bin_commit'],cases=remaining,
            original_placement_preserved=True,new_tickets_created=False,scientific_dispatch_admitted=False)
        support.save(ctx.out/'remaining-cases.json',manifest)
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            original_cases_checked=20,paired_scientific_conditions_checked=10,remaining_cases=16,
            original_placement_counts=by_node,consumed_cases=consumed,
            remaining_roster=support.ref(ctx.out/'remaining-cases.json'),scientific_faults_rejected=faults,
            original_executor_source_record=support.record(OWN/'p8_activity_case_execution.py'))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
