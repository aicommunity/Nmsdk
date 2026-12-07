from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json, os, sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
linux=r'''from pathlib import Path
import hashlib,json,subprocess,sys
B=Path(BASE);sys.path.insert(0,ACTOR)
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
p=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect();result=dict(capacity=p.get('capacity'),reserved=p.get('reserved'),jobs=[])
for job in JOBS:
 O=B/'readbacks'/job;row=dict(job=job)
 for name in ('terminal.json','failure.json'):
  f=O/name
  if f.is_file():row[name]=dict(file=dict(path=str(f),size=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()),value=json.loads(f.read_bytes()))
 result['jobs'].append(row)
print(json.dumps(result))
'''
tasks=[('M40','17','python3',linux.replace('BASE',repr('/media/user/Data/TimeLearnerRefactor')).replace('ACTOR',repr('/media/user/Data/TimeLearnerRefactor/operators/split-output-archive-55405cc0632a-20261202-r2')).replace('JOBS',repr(['M40-ClassicNs-cadence32-local-SomaLT-gallery-20261202-r3','M40-ClassicNs32-SomaLT-report-cache-20261202','M40-ClassicRs-long16-local-SomaLT-gallery-20261202']))),('Jump12','12','python3',linux.replace('BASE',repr('/home/user/Nmsdk-experiments')).replace('ACTOR',repr('/home/user/Nmsdk-experiments/operators/closed-catalogue-reader-69cad669d494-20261202')).replace('JOBS',repr(['classic-rs-cold32-snapshot-r6-jump12-20261202'])))]
def one(t):
 name,ip,py,script=t
 try:return dict(name=name,result=remote('parallel-finish-context-'+name+'-20261202',ip,script,py=py))
 except Exception as e:return dict(name=name,error=repr(e))
with ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(one,tasks))
(T/'tl-parallel-finish-context-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:
 if 'error'in r:print(json.dumps(r));continue
 v=r['result'];print(json.dumps(dict(name=r['name'],capacity=v['capacity'],reserved=v['reserved'],jobs=[dict(job=x['job'],terminal_fields=list(x.get('terminal.json',{}).get('value',{})),failure=x.get('failure.json',{}).get('value',{}).get('reason'))for x in v['jobs']]),ensure_ascii=False))
