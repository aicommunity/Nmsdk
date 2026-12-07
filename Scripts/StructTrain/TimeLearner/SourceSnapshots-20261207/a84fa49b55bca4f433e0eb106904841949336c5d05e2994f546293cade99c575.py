from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json, os, sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
linux=r'''from pathlib import Path
import json,subprocess
B=Path(BASE);rows=[]
for job in JOBS:
 O=B/'readbacks'/job;C=B/'requests'/job;q=json.loads((C/'request.json').read_bytes())
 state=subprocess.run(['systemctl','--user','show',q['unit']+'.service','-p','MainPID','-p','ActiveState','-p','SubState','-p','InvocationID'],capture_output=True,text=True).stdout
 row=dict(job=job,unit=state)
 for name in ('progress.json','terminal.json'):
  p=O/name
  if p.is_file():
   v=json.loads(p.read_bytes());row[name]={k:v[k]for k in ('execution','stage','phase','completed','completed_cases','expected_cases','reason','new_Native_calls','validity','all_native_groups_closed','published','manifest')if k in v}
 if 'cold32' in job:row['native_csv_files']=len(list(O.glob('train/native/*.csv')))
 rows.append(row)
print(json.dumps(rows))
'''
tasks=[('M40','17','python3',linux.replace('BASE',repr('/media/user/Data/TimeLearnerRefactor')).replace('JOBS',repr(['M40-ClassicNs-cadence32-local-SomaLT-gallery-20261202-r3','M40-ClassicNs32-SomaLT-report-cache-20261202']))),('Jump12','12','python3',linux.replace('BASE',repr('/home/user/Nmsdk-experiments')).replace('JOBS',repr(['classic-rs-cold32-snapshot-r6-jump12-20261202'])))]
def one(t):
 name,ip,py,script=t
 try:return dict(name=name,result=remote('parallel-owned-progress-1640-'+name+'-20261202',ip,script,py=py))
 except Exception as e:return dict(name=name,error=repr(e))
with ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(one,tasks))
(T/'tl-parallel-owned-progress-1640-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
for r in rows:print(json.dumps(r,ensure_ascii=False))
