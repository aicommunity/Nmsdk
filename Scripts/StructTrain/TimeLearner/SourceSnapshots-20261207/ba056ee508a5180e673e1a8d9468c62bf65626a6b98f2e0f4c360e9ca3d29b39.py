from pathlib import Path
import os,sys,json,subprocess,hashlib,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote

def get4():
 s='''from pathlib import Path
import json,hashlib
B=Path('/home/user/Nmsdk-experiments');J='Worker4-final-BranchNs-Fast3-DATA4-independent24-gallery48-20261205-r1';O=B/'readbacks'/J
r={n:json.loads((O/n).read_bytes()) for n in ('receipt.json','terminal.json','negative-source-bindings.json','restoration-and-source-readback.json')}
cache=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner')/J
r['cache_manifest']=json.loads((cache/'cache.json').read_bytes())
def record(p):
 b=p.read_bytes();return dict(path=str(p),size=len(b),sha256=hashlib.sha256(b).hexdigest())
r['terminal_record']=record(O/'terminal.json');r['cache_manifest_record']=record(cache/'cache.json')
trials=r['receipt.json']['metrics']['Test']['trials']
ids={c:next(t['sample_id'] for t in trials if t['classification']==c) for c in ('TP','FP','TN')}
selected=[('soma-'+c,'soma/test-'+ids[c]+'-positive-full.png') for c in ('TP','FP','TN')]
selected += [('lt-TP-full','lt/test-'+ids['TP']+'-positive-full.png'),('lt-TP-detail','lt/test-'+ids['TP']+'-native-detail.png')]
r['selected']=[dict(label=k,**record(cache/p)) for k,p in selected]
print(json.dumps(r))
'''
 r=remote('goal-BranchNsFast-independent-selected-20261205','4',s,timeout=55)
 (T/'tl-goal-BranchNsFast-independent-selected-20261205.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
 print('4 receipt keys',list(r['receipt.json']),'selected',[(v['label'],v['size']) for v in r['selected']])
 return r

def get17():
 s='''from pathlib import Path
import json,sys
sys.path.insert(0,'/media/user/Data/TimeLearnerRefactor/operators/matched-physical-485c2ee51047-20261204')
from Scripts.StructTrain.TimeLearner.contained_process import inspect
P=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/M40-final-Classic-Ns-Fast3-cold-20261204-r1/train')
r={'root':str(P),'files':[str(p) for p in (P/'process'/'contained').iterdir()]}
for p in (P/'process'/'contained').glob('*.json'):
 try:
  v=json.loads(p.read_bytes())
  if v.get('kind')=='timelearner_contained_binding':r['Native']=inspect(v)
  else:r[p.name]=v
 except (ValueError,TypeError):pass
print(json.dumps(r))
'''
 r=remote('goal-final-ClassicNsFast-native-handle-20261205','17',s,timeout=55)
 (T/'tl-goal-final-ClassicNsFast-native-handle-20261205.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
 print('17 Native',r.get('Native',{}).get('execution'),r.get('Native',{}).get('all_processes_closed'),'records',len(r['files']))
 return r

with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 fs=[pool.submit(get4),pool.submit(get17)]
 for f in fs:
  try:f.result()
  except Exception as e:print(type(e).__name__,repr(e))
