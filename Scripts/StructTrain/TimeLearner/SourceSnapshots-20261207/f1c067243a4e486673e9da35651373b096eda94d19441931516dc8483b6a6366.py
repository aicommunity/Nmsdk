import sys,os,json,concurrent.futures,hashlib
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
old=T/'M40-matched-ClassicNs-native-frozen8-20261204-r1-controls'
q=json.loads((old/'request.json').read_bytes())
s='''import json,sys
from pathlib import Path
A=Path('/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
B=Path('/home/user/Nmsdk-experiments');j='Jump12-matched-ClassicRs-legacy-native-Train-20261204-r4';W=Path('/home/user/TimeLearnerCadenceOutputs')/j/'ClassicRsLegacy';d=W/'native/matched-training/Classic-Rs/legacy'
r=dict(source={k:file_record(d/n) for k,n in [('model_archive','physical-model-archive.json'),('dataset','dataset-snapshot.json'),('configuration','configuration.json'),('raw_final_state','raw-final-state.json')]},closure=inspect(W/'process/contained'),result=json.loads((d/'result.json').read_bytes()),runtime=file_record(B/'readbacks/Jump12-matched-scientific-two-fixtures-build-20261204-r3/test-runtime.json'))
print(json.dumps(r))
'''
r=remote('prepare-ClassicRs-legacy-evaluation-20261204','12',s,timeout=50)
assert r['closure']['all_processes_closed'] and r['result']['physical_model_revision']=='cb3cb0340c55990d306b452b965936c247083c3af0de96f5d841c1168b098745'
job='Jump12-matched-ClassicRs-legacy-frozen8-20261204-r1';D=T/(job+'-controls');assert not D.exists();D.mkdir()
q.update(job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204',sdk_source='/home/user/Nmsdk-builds/Jump12-H1-native-SDK-20261203-r2/source',primary_output='/home/user/TimeLearnerCadenceOutputs/'+job,primary_registry='/home/user/Nmsdk-experiments/resource-reservations.sqlite3',runtime_manifest=r['runtime'],source=r['source'],source_model_revision=r['result']['physical_model_revision'],minimum_metadata_free_bytes=32*1024**3,purpose='Real baseline, threshold confirmation and frozen Test of the actual retained Classic Rs legacy final graph. No new Train, no model repair during Test and no convergence claim. The concrete Classic Ns stale-source defect is separately recorded and graph validity will be interpreted explicitly.')
(D/'worker.py').write_bytes((old/'worker.py').read_bytes());(D/'controller.py').write_bytes((old/'controller.py').read_bytes())
q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();q['controller_sha256']=hashlib.sha256((D/'controller.py').read_bytes()).hexdigest()
(D/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
res=control_dispatch('12',q['base'],job,D,memory=8*1024**3,wall=7600)
(T/(job+'-dispatch.json')).write_text(json.dumps(res,indent=2),'utf8')
print(json.dumps(dict(job=job,dispatch=res),ensure_ascii=False))
s2='''import json
from pathlib import Path
p=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/matched-legacy-V2-20261204/M40-matched-ClassicNs-legacy-native-Train-20261204-r1/ClassicNsLegacy/native/matched-training/Classic-Ns/legacy/events.json')
e=json.loads(p.read_bytes())['events'];out=[];last=None
for r in e:
 if r['lengths']!=last:
  out.append({k:r[k] for k in ['model_time','lengths','synapses','tip_rs']});last=r['lengths']
 if len(out)==10:break
print(json.dumps(out))
'''
e=remote('legacy-first-growth-events-20261204','17',s2,timeout=40)
(T/'tl-legacy-first-growth-events-20261204.json').write_text(json.dumps(e,indent=2),'utf8');print(json.dumps(dict(first_growth_events=e)))
