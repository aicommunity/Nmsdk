from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,subprocess,datetime
B=Path('/home/user/timelearner-refactor');sys.path.insert(0,str(B/'operators/generated-json-197819aee79e-20261201'));from Scripts.StructTrain.TimeLearner.contained_process import inspect
j='Elder-ClassicNs-quarter-length8-pair-20261201-r2';M=B/'readbacks'/j;O=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner')/j;files={}
for n in ['failure.json','terminal.json','declaration-tests.json','progress.json']:
 p=M/n
 if p.is_file():
  v=json.loads(p.read_bytes());files[n]={k:x for k,x in v.items()if k not in ['log','traceback','receipt','rows']}
groups={}
for p in O.glob('*-train/process/contained'):
 if(p/'request.json').is_file():groups[p.parent.parent.name]=inspect(p)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),job=j,controller=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True),files=files,owned_native_groups=groups,preflight_accepted=(M/'preflight-accepted.json').is_file())))
'''
print(json.dumps(remote('Elder-Ns-r2-live-20261201','11',s,timeout=60)))
