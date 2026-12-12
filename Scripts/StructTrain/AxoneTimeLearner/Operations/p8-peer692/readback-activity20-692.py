"""Read exact published activity691 configs and actual active tickets; no Native."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer692-source-01')
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('activity692_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_activity20_published_config_readback' and P['Native_allowed'] is
    P['first_claim_consumption_allowed'] is P['new_tickets_allowed'] is False,'read_only_published_configuration_gate')
ctx=support.PeerControl(692,Path(__file__),P,source_files=6)
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')


def worker():
    result=dict(complete=False,Native_executed=False,new_reservations_created=False,
                first_claim_consumed=False,scientific_dispatch_admitted=False)
    try:
        own,_=ctx.declaration()
        import p8_activity_semantics as science
        import p8_activity_case_execution as execution
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        cache={}
        def raw(path):
            if path not in cache:cache[path]=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
            return cache[path]
        directory=D/'Reviews/p8-activity691-admission-closed-01'
        inventory=json.loads(raw(RAW+'p8-activity691/raw-inventory.json'))
        support.need(len(inventory)==69,'complete_original_admission_snapshot')
        for row in inventory:
            value=raw(RAW+'p8-activity691/'+row['name'])
            support.need(dict(bytes=len(value),sha256=science.hashlib.sha256(value).hexdigest())==
                {k:row[k] for k in ('bytes','sha256')} and (directory/row['name']).read_bytes()==value,
                'every_original691_snapshot_byte')
        proof=json.loads(raw(RAW+'p8-activity691/verification.json'))
        owner=json.loads(raw(RAW+'p8-activity691/owner.json'))
        support.need(proof['complete'] is proof['reservations_created'] is True and proof['cases']==20 and
            proof['Native_executed'] is proof['first_claim_consumed'] is False and support.natural(owner),
            'actual_closed691_no_model_reexecution')
        for name in ('verification.json','owner.json'):
            path=support.C/'p8-peer689-aqua3060-01'/name
            support.need(path.read_bytes()==raw(RAW+'p8-activity689/'+name),'exact_actual689_preclaim_qualification')
        qualified=json.loads(raw(RAW+'p8-activity689/verification.json'))
        support.need(qualified['complete'] is qualified['actual_preclaim_controlplane_qualified'] is True and
            qualified['activity_executor_source_record']==support.record(OWN/'p8_activity_case_execution.py') and
            support.natural(json.loads(raw(RAW+'p8-activity689/owner.json'))),'same_actual_qualified_executor')
        queue=json.loads(raw(BASE+'operations-v1/activity20-queue-v1.json'))
        science.validate_queue(queue,raw)
        pool=DiskCapacity(support.C/'p8-activity691-capacity-v1');records=[];keys=set();faults=[]
        for row in queue['cases']:
            case=row['case_id'];a=json.loads(raw(RAW+'p8-activity691/cases/'+case+'/admission.json'))
            config=raw(a['generated_config_workspace_path']);source=raw(row['source']['workspace_path'])
            support.need(config==raw(RAW+'p8-activity691/cases/'+case+'/runtime-case.json'),'exact_published_configuration')
            value=execution.validate_case(row,source,config,a,node=a['execution_node'])
            active=pool.admit(a['capacity_ticket']['path'],case_id=case,
                root_commit=a['central_capacity_admission']['ticket']['root_commit'],
                storage_id=pool.capability['storage_id'],minimum_bytes=8*1024**3)
            support.need(all(active[k]==a['central_capacity_admission'][k] for k in ('ticket','ticket_record')) and
                not Path(a['first_claim']).parent.exists(),'actual_reserved_ticket_and_unconsumed_claim')
            key=a['physical_execution_sha256'];support.need(key not in keys,'unique_all20_keys');keys.add(key)
            records.append(dict(case_id=case,attempt_id=a['attempt_id'],node=a['execution_node'],physical_key=key,
                config_record=a['runtime_case'],ticket_record=a['capacity_ticket']))
        # Mutate actual declarations, not the underlying files or allocations.
        for field,value in (('first_claim_consumed',True),('execution_node','WRONG'),('automatic_retry_allowed',True)):
            wrong=copy.deepcopy(a);wrong[field]=value
            try:execution.validate_case(row,source,config,wrong,node=a['execution_node'])
            except ValueError:faults.append(field)
            else:raise ValueError('accepted_actual_admission_fault_'+field)
        support.need(len(records)==20 and len(faults)==3,'all20_published_conditions_and_faults')
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],cases=records,
            all20_exact_Git_configurations_verified=True,all20_active_reservations_verified=True,
            actual_admission_faults_rejected=faults,activity_executor_source_record=support.record(OWN/'p8_activity_case_execution.py'),
            qualification689_record=support.ref(support.C/'p8-peer689-aqua3060-01/verification.json'),
            production_wrapper_and_closed_archive_contract_still_required=True)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
