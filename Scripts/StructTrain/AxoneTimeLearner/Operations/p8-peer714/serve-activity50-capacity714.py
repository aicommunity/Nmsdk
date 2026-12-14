"""Serve fresh reads of two original691 allocations, never run a model."""
import json
from pathlib import Path
import re
import sys
import time
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer714-source-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_activity_capacity_rpc as rpc
import p8_private_claim_ownership as ownership
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_activity50_read_only_capacity_service' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','claims_change_allowed','new_reservations_allowed')) and
    P['maximum_wait_seconds']==86400 and P['maximum_requests']==32,'bounded_read_only_two_case_service')
ctx=support.PeerControl(714,Path(__file__),P,source_files=7)
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-activity50-central712/'
SERVICE=D/rpc.SERVICE_RELATIVE


def check_message(message,rows,pool):
    support.need(message['kind']=='axone_activity50_capacity_request' and message['schema_version']==1 and
        re.fullmatch('[0-9a-f]{32}',message['request_id']) and message['execution_node']=='MINIPC' and
        message['role'] in ('qualification','dispatch') and message['case_id'] in rows,'declared_request_scope')
    a=rows[message['case_id']]
    support.need(message['attempt_id']==a['attempt_id'] and message['physical_execution_sha256']==a['physical_execution_sha256'] and
        message['ticket_record']=={k:a['capacity_ticket'][k] for k in ('bytes','sha256')} and
        message['configuration_record']=={k:a['runtime_case'][k] for k in ('bytes','sha256')},'exact_original_case_ticket_and_configuration')
    support.need(not Path(a['first_claim']).parent.exists(),'permanent_claim_already_consumed')
    ticket=a['central_capacity_admission']['ticket']
    active=pool.admit(a['capacity_ticket']['path'],case_id=a['case_id'],root_commit=ticket['root_commit'],
        storage_id=ticket['storage_id'],minimum_bytes=8*1024**3)
    support.need(all(active[k]==a['central_capacity_admission'][k] for k in ('ticket','ticket_record')),'same_original691_allocation')
    with pool.transaction() as db:
        allocation=db.execute('SELECT state,case_id,attempt_id FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
        support.need(allocation is not None and allocation['state']=='reserved' and allocation['case_id']==a['case_id'] and
            allocation['attempt_id']==a['attempt_id'],'fresh_actual_reserved_state')
    return active


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,claims_changed=False,new_reservations_created=False)
    try:
        own,_=ctx.declaration();base=C/'p8-peer712-aqua3060-01'
        for name in ('verification.json','owner.json'):
            support.need((base/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),'exact_closed712')
        proof=support.read(base/'verification.json')
        support.need(proof['complete'] is proof['pair_physics_and_inputs_identical'] is True and
            len(proof['cases'])==2 and support.natural(support.read(base/'owner.json')),'two_original_centrally_checked_cases')
        rows={r['admission']['case_id']:r['admission'] for r in proof['cases']}
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        pool=DiskCapacity(C/'p8-activity691-capacity-v1')
        # Exercise the actual central reader before advertising readiness.
        controls=[]
        for a in rows.values():
            message=dict(kind='axone_activity50_capacity_request',schema_version=1,request_id='1'*32,
                execution_node='MINIPC',role='qualification',case_id=a['case_id'],attempt_id=a['attempt_id'],
                physical_execution_sha256=a['physical_execution_sha256'],ticket_record={k:a['capacity_ticket'][k] for k in ('bytes','sha256')},
                configuration_record={k:a['runtime_case'][k] for k in ('bytes','sha256')},requester={})
            check_message(message,rows,pool)
            for key,bad in [('execution_node','AQUA3060'),('physical_execution_sha256','0'*64),('ticket_record',{})]:
                changed=dict(message);changed[key]=bad
                try:check_message(changed,rows,pool)
                except ValueError:controls.append(a['case_id']+':'+key)
                else:raise ValueError('bad_capacity_request_accepted_'+key)
        SERVICE.mkdir(parents=True,exist_ok=False);(SERVICE/'requests').mkdir();(SERVICE/'responses').mkdir()
        actor=ownership.current_owner(ctx.job,ctx.entry,P['limits'])
        ready=dict(kind='axone_activity50_capacity_service_ready',schema_version=1,producer_root=own['root_commit'],
            producer_bin=own['bin_commit'],case_ids=list(rows),Native_allowed=False,models_allowed=False,
            claims_change_allowed=False,new_reservations_allowed=False,current_owner=actor,
            maximum_wait_seconds=86400,maximum_requests=32,metadata_controls_rejected=controls)
        support.save(SERVICE/'service-ready.json',ready);ready_record=support.record(SERVICE/'service-ready.json')
        support.save(ctx.out/'service-preflight.json',dict(complete=True,ready=support.ref(SERVICE/'service-ready.json'),
            cases=2,actual_central_positive_checks=2,metadata_controls_rejected=controls,models_executed=False))
        deadline=time.monotonic()+86400;handled={}
        while time.monotonic()<deadline and len(handled)<32:
            for path in sorted((SERVICE/'requests').glob('*.json')):
                name=path.stem
                if name in handled:continue
                support.need(re.fullmatch('[0-9a-f]{32}',name) and not path.is_symlink() and not path.is_junction(),
                    'contained_finite_request_name')
                try:message=support.read(path,65536)
                except (OSError,ValueError):continue
                reply=dict(kind='axone_activity50_capacity_response',schema_version=1,producer_root=own['root_commit'],
                    request_id=name,case_id=message.get('case_id'),request_record=support.record(path),service_ready_record=ready_record,
                    Native_executed=False,models_executed=False,claims_changed=False,new_reservations_created=False,active=False)
                try:
                    support.need(message['request_id']==name,'request_filename_identity')
                    active=check_message(message,rows,pool)
                    reply.update(active=True,actual_active_admission=active,allocation_state='reserved',permanent_claim_absent=True)
                except Exception:reply['error']=traceback.format_exc()[-3000:]
                support.need(reply['request_record']==support.record(path),'request_unchanged_during_capacity_read')
                support.save(SERVICE/'responses'/path.name,reply);handled[name]=dict(case_id=reply['case_id'],active=reply['active'])
                if len(handled)==32:break
            time.sleep(.5)
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            handled=handled,ready=support.ref(SERVICE/'service-ready.json'),scientific_dispatch_admitted=False,
            stop_reason='request_bound' if len(handled)==32 else 'bounded_service_wait_ended')
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
