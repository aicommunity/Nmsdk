import copy
import importlib.util
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer686-source-01')
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('activity686_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_activity_semantics_qualification' and P['Native_allowed'] is False and
    P['limits']==dict(memory_bytes=1073741824,maximum_processes=16,maximum_wall_seconds=600),'finite_metadata_only')
ctx=support.PeerControl(686,Path(__file__),P,source_files=5)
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
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            faults_rejected=faults,scientific_execution_admitted=False)
    except Exception:result.update(complete=False,error=traceback.format_exc())
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1

if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
