from pathlib import Path
import os,sys,json,concurrent.futures,datetime
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import sys,json,subprocess,hashlib,datetime
B=Path(BASE);sys.path.insert(0,str(B/'operators'/ACTOR));from Scripts.StructTrain.TimeLearner.contained_process import inspect
out=[]
for j in JOBS:
 O=B/'readbacks'/j;C=B/'requests'/j;row=dict(job=j,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True),files={})
 for name in ['terminal.json','failure.json','launch-failure.json','progress.json','declaration-tests.json']:
  p=O/name
  if p.is_file():
   v=json.loads(p.read_bytes());row['files'][name]={k:x for k,x in v.items()if k not in ['rows','cases','log','traceback','receipt']}
 if (C/'.git').is_dir():row['control_commit']=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip()
 p=C/'declared-conditions.json'
 if p.is_file():
  raw=p.read_bytes();v=json.loads(raw);row['declared_conditions']=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),count=len(v['all_conditions']))
 if 'progress.json'in row['files']and row['files']['progress.json'].get('phase')=='long-r0-reset':
  group=O/'long-r0-reset/run/process/contained'
  if(group/'request.json').is_file():row['owned_native_group']=inspect(group)
 out.append(row)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=out)))
'''
tasks=[('Worker4','4','/home/user/Nmsdk-experiments','publication-LT-67050207245b-20261201',['classic-ns-tau-cquarter-cadence32-worker4-20261201']),('Elder','11','/home/user/timelearner-refactor','generated-json-197819aee79e-20261201',['Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r8','Elder-ClassicNs-quarter-length8-pair-20261201'])]
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for n,f in [(n,pool.submit(remote,n+'-six-and-Ns-queue-cycle13-20261201',ip,s.replace('BASE',repr(b)).replace('ACTOR',repr(a)).replace('JOBS',repr(jobs)),timeout=60))for n,ip,b,a,jobs in tasks]:
  try:print(json.dumps(dict(worker=n,result=f.result())))
  except Exception as e:print(json.dumps(dict(worker=n,error=repr(e))))
