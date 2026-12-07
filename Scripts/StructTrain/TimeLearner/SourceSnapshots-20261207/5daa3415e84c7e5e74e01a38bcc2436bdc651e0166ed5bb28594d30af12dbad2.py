from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/Nmsdk-experiments/operators/inhibition-launch-cd04b86193cd-20261203')
from Scripts.StructTrain.TimeLearner.runtime import file_record
O=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-inhibition-ClassicRs-NextSeg-retained-recognition-20261203-r1');N=O/'frozen-test/native';job=json.loads((O/'frozen-test-job.json').read_bytes());r={}
for p in sorted(N.glob('trial-*.json')):
 v=json.loads(p.read_bytes());row=dict(record=file_record(p),keys=list(v))
 for k,x in v.items():
  if any(s in k.lower()for s in ('spik','onset','label','input','sample','complete','trial','stimulus','window')):
   row[k]=x if not isinstance(x,list)or len(x)<20 else dict(length=len(x))
  if isinstance(x,dict):
   fields={a:b for a,b in x.items()if any(s in a.lower()for s in ('spik','onset','label','input','sample','complete','trial','stimulus','window'))}
   if fields:row[k]=fields
 r[p.name]=row
print(json.dumps(dict(trials=r,terminal=file_record(O/'terminal.json'),job_top_keys=list(job))))
'''
r=remote('ClassicRs-NextSeg-actual-target-timing','12',s);(T/'tl-ClassicRs-NextSeg-actual-target-timing-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r)[:6500])
