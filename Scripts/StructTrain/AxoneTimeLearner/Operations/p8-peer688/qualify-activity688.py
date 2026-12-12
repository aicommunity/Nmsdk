import copy
import importlib.util
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer688-source-01')
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('activity688_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_activity_executor_preflight_qualification' and P['Native_allowed'] is False and
    P['limits']==dict(memory_bytes=1073741824,maximum_processes=16,maximum_wall_seconds=600),'finite_metadata_only')
ctx=support.PeerControl(688,Path(__file__),P,source_files=6)
QUEUE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/operations-v1/activity20-queue-v1.json'

def worker():
    result=dict(complete=False,Native_executed=False,new_claims_created=False,new_reservations_created=False)
    try:
        own,_=ctx.declaration()
        import p8_activity_semantics as activity
        def raw(path):return ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
        queue=json.loads(raw(QUEUE));result.update(activity.validate_queue(queue,raw));faults=[]
        original=queue['cases'][0];source=json.loads(raw(original['source']['workspace_path']))
        for field,value in (('teacher_enabled',True),('local_feedback_enabled',False),('plasticity_enabled',False),
                            ('target_sample_id','matrix_0'),('learning_presentations',119)):
            altered=copy.deepcopy(source);altered['training_binding']['receiver_targets'][0][field]=value
            data=json.dumps(altered,sort_keys=True,allow_nan=False).encode();row=copy.deepcopy(original)
            row['source'].update(bytes=len(data),sha256=activity.hashlib.sha256(data).hexdigest())
            try:activity.validate_source(row,data)
            except ValueError:faults.append(field)
            else:raise ValueError('accepted_semantic_fault_'+field)
        support.need(len(faults)==5,'all_activity_faults_rejected')
        promotions=0;runtime_faults=[]
        for row in queue['cases']:
            source_raw=raw(row['source']['workspace_path']);actual=json.loads(source_raw)
            actual['runtime_execution_allowed']=True;actual['independent_Test_available_to_training']=False
            checked=activity.validate_runtime_science(row,source_raw,actual)
            support.need(checked['runtime_authority_verified'] is checked['resource_authority_verified'] is False,
                         'science_guard_does_not_grant_execution_authority')
            promotions+=1
        row=queue['cases'][0];source_raw=raw(row['source']['workspace_path']);actual=json.loads(source_raw)
        actual.update(runtime_execution_allowed=True,independent_Test_available_to_training=False)
        edits=[('teacher',lambda v:v['training_binding']['receiver_targets'][0].__setitem__('teacher_enabled',True)),
               ('one_ULP_ISI',lambda v:v['training_binding']['receiver_targets'][0]['original_row']['isi_s'].__setitem__(0,
                   __import__('math').nextafter(v['training_binding']['receiver_targets'][0]['original_row']['isi_s'][0],float('inf')))),
               ('binary64_bits',lambda v:v['training_binding']['receiver_targets'][0]['isi_binary64_be'].__setitem__(0,'0000000000000000')),
               ('signed_zero',lambda v:v['training_binding']['physical_and_algorithm_parameters']['axon'].__setitem__('node_threshold_off',-0.0)),
               ('numeric_type',lambda v:v['training_binding']['physical_and_algorithm_parameters']['axon'].__setitem__('node_threshold_off',0)),
               ('Test_access',lambda v:v.__setitem__('independent_Test_available_to_training',True)),
               ('schedule',lambda v:v.__setitem__('schedule','safe_step_round_robin'))]
        for label,edit in edits:
            changed=copy.deepcopy(actual);edit(changed)
            try:activity.validate_runtime_science(row,source_raw,changed)
            except ValueError:runtime_faults.append(label)
            else:raise ValueError('accepted_runtime_science_fault_'+label)
        support.need(promotions==20 and len(runtime_faults)==7,'all_runtime_science_controls')
        import p8_activity_case_execution as executor
        preflights=0;execution_faults=[]
        for row in queue['cases']:
            source_raw=raw(row['source']['workspace_path']);actual=json.loads(source_raw)
            attempt='metadata-only-'+row['case_id'];key=activity.hashlib.sha256(source_raw).hexdigest()
            ticket=dict(attempt_id=attempt,case_id=row['case_id'],reserved_bytes=8*1024**3,purpose='native')
            central=dict(ticket=ticket)
            actual.update(runtime_execution_allowed=True,independent_Test_available_to_training=False,
                native_case_id=row['case_id'],native_attempt_id=attempt,planned_physical_execution_sha256=key,
                repaired_runtime_fingerprint=executor.FP,actual_resource_ticket=central)
            data=json.dumps(actual,sort_keys=True,allow_nan=False).encode()
            admission=dict(complete=True,execution_node='AQUA3060',case_id=row['case_id'],attempt_id=attempt,
                physical_execution_sha256=key,runtime_case=dict(bytes=len(data),sha256=activity.hashlib.sha256(data).hexdigest()),
                scientific_runtime_fingerprint=executor.FP,native_ID=executor.ID,native_limits=executor.NATIVE,
                outer_limits=executor.OWNER,first_claim_consumed=False,independent_Test_admitted=False,
                automatic_retry_allowed=False,central_capacity_admission=central)
            executor.validate_case(row,source_raw,data,admission,node='AQUA3060');preflights+=1
            if preflights==1:
                for field,value in (('execution_node','MINIPC'),('first_claim_consumed',True),
                                    ('automatic_retry_allowed',True),('independent_Test_admitted',True),
                                    ('native_ID','Another.Test')):
                    changed=copy.deepcopy(admission);changed[field]=value
                    try:executor.validate_case(row,source_raw,data,changed,node='AQUA3060')
                    except ValueError:execution_faults.append(field)
                    else:raise ValueError('accepted_executor_fault_'+field)
        support.need(preflights==20 and len(execution_faults)==5,'all_execution_metadata_controls')
        result.update(executor_preflights_checked=preflights,executor_faults_rejected=execution_faults,
            activity_executor_source_record=support.record(OWN/'p8_activity_case_execution.py'),
            actual_capacity_runtime_owner_and_gate_path_qualified=False,
            synthetic_admission_metadata_is_not_execution_authority=True)
        result.update(promoted_science_contracts_checked=promotions,runtime_science_faults_rejected=runtime_faults,
                      full_numerical_adapter_qualified_on_actual_activity_archive=False)
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            faults_rejected=faults,scientific_execution_admitted=False)
    except Exception:result.update(complete=False,error=traceback.format_exc())
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1

if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
