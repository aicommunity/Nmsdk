from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json,subprocess,sys
p=PAYLOAD;B=Path(p['base']);O=B/'readbacks'/p['job'];C=B/'readbacks'/(p['job']+'-controller');sys.path.insert(0,str(B/'operators/count-C-factor-87cb3f4e-20261130'));from Scripts.StructTrain.TimeLearner.contained_process import inspect
r={}
for root in [O,C]:
 for name in ['terminal.json','exception.json','supervisor-result.json','preflight-accepted.json']:
  if(root/name).exists():r[str((root/name).relative_to(B))]=json.loads((root/name).read_bytes())
for group in [C/'process/contained',O/'preflight/process/contained',O/'factor-preflight/process/contained',O/'train/process/contained']:
 if(group/'request.json').exists():
  v=inspect(group);r[str(group.relative_to(B))]={k:v[k]for k in('all_processes_closed','binding')if k in v}
for p in O.rglob('stderr.log'):
 if p.stat().st_size:r[str(p.relative_to(B))]=p.read_text(errors='replace')[-1500:]
print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'COn-current-'+p['ip'],p['ip'],s.replace('PAYLOAD',repr(p))):p['ip']for p in [dict(ip='12',base='/home/user/Nmsdk-experiments',job='classic-nsgen-con-jump12-20261130-r2'),dict(ip='17',base='/media/user/Data/TimeLearnerRefactor',job='branch-nsgen-con-m40-20261130-r2')]}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:6500])
  except BaseException as ex:print(fs[f],str(ex))
