from pathlib import Path
import os,sys,json,ast,hashlib
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
v=json.loads((T/'tl-Worker4-balanced-preflight-inputs-20261202.json').read_bytes());old=v['campaign']
gate=json.loads((T/'tl-Worker4-Ns-balanced-gate36-dispatch-20261202.json').read_bytes());G=T/(gate['request']['job_id']+'-controls')/'request.json'
baseline=json.loads((R/'Docs/StructTrain/TimeLearner/ClassicNsCadenceStarted-20261201.json').read_bytes())['worker4']['jobs'][0]
state=dict(line.split('=',1)for line in baseline['state'].splitlines());assert state['MainPID']=='1262206'
job='classic-ns-balanced-short16-worker4-20261202';D=T/(job+'-controls');assert not D.exists();D.mkdir()
worker='''from pathlib import Path
import sys,json
sys.dont_write_bytecode=True
request=Path(sys.argv[1]).resolve(strict=True);q=json.loads(request.read_bytes());sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.linux_parallel_frozen_orders import main
main(sys.argv[1:])
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q=dict(kind='timelearner_linux_parallel_frozen_orders',schema_version=4,base='/home/user/Nmsdk-experiments',job_id=job,unit='timelearner-'+job,
 actor=v['actor']['path'],actor_commit=v['actor']['commit'],source_root_commit=v['actor']['commit'],cadence='short',model_branch=False,
 concurrency=1,controller_memory_bytes=4*1024**3,worker_memory_bytes=4*1024**3,native_memory_bytes=2*1024**3,
 maximum_wait_seconds=18000,maximum_campaign_seconds=86400,native_wall_seconds=7200,
 maximum_output_bytes=16*1024**3,maximum_case_output_bytes=1024**3,
 output_root='/home/user/TimeLearnerCadenceOutputs',output_registry=None,controller_disk_bytes=8*1024**2,
 minimum_controller_free_bytes=32*1024**3,minimum_output_free_bytes=32*1024**3,
 sdk_source=old['sdk_source'],runtime=old['runtime'],source_manifest=old['source_manifest'],model=old['model'],source_catalogue=old['source_catalogue'],
 model_revision=old['model_revision'],threshold=old['threshold'],original_training_outcome=old['original_training_outcome'],
 predecessor_request=v['campaign_file'],predecessor_owner=v['owner'],predecessor_unit=v['source_unit'],predecessor_invocation_id=state['InvocationID'],
 design_gate_request=dict(path=old['execution_root']+'/requests/'+gate['request']['job_id']+'/request.json',size=G.stat().st_size,sha256=gate['launch']['request_sha256']),
 completed_case_reuse={},worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest())
assert q['controller_memory_bytes']+q['concurrency']*(q['worker_memory_bytes']+q['native_memory_bytes'])==10*1024**3
assert q['controller_memory_bytes']+2*(q['worker_memory_bytes']+q['native_memory_bytes'])>15*1024**3-3*1024**3
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('4',q['base'],job,D,memory=q['controller_memory_bytes'],wall=110000)
(T/'tl-Worker4-Ns-balanced-short16-dispatch-20261202.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=launch,expected_conditions=16,expected_observations=128,new_Train=False,new_threshold_selection=False,aggregate_memory_GiB=10,concurrency=1,waits_for_actual_36_case_gate=True)))
