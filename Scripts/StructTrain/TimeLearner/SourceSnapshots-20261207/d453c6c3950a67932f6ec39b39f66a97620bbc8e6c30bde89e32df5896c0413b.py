from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import hashlib,json,subprocess
B=Path(BASE);rows=[]
for job in JOBS:
 O=B/'readbacks'/job;q=json.loads((B/'requests'/job/'request.json').read_bytes())
 row=dict(job=job,unit=subprocess.run(['systemctl','--user','show',q['unit'],'-p','MainPID','-p','ActiveState','-p','InvocationID'],capture_output=True,text=True).stdout)
 for name in ['terminal.json','failure.json','tests.json','progress.json']:
  p=O/name
  if p.is_file():row[name]=dict(file=dict(path=str(p),size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()),value=json.loads(p.read_bytes()))
 if 'gate36'in job and not(O/'terminal.json').exists():
  row['logs']=[]
  for p in (O/'process').rglob('*.log'):
   if p.is_file():
    with p.open('rb')as f:f.seek(max(0,p.stat().st_size-1400));row['logs'].append(dict(path=str(p),tail=f.read().decode('utf8','replace')))
 rows.append(row)
print(json.dumps(rows))
'''
tasks=[('M40','17','/media/user/Data/TimeLearnerRefactor',['M40-ClassicRs-long16-local-SomaLT-gallery-20261202','M40-ClassicRs-long16-SomaLT-report-cache-20261202']),('Worker4','4','/home/user/Nmsdk-experiments',['Worker4-ClassicNs-balanced-source-gate36-20261202','classic-ns-balanced-short16-worker4-20261202-r2'])]
def one(t):
 n,ip,B,j=t
 try:return dict(name=n,result=remote('current-galleries-Ns36-'+n+'-20261202',ip,s.replace('BASE',repr(B)).replace('JOBS',repr(j))))
 except Exception as e:return dict(name=n,error=repr(e))
with ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(one,tasks))
(T/'tl-current-galleries-and-Ns36-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for row in rows:
 if 'error'in row:print(json.dumps(row));continue
 for r in row['result']:
  print(json.dumps(dict(host=row['name'],job=r['job'],unit=r['unit'],terminal={k:v for k,v in r.get('terminal.json',{}).get('value',{}).items()if k in('execution','observations','testsRun','soma_figures','LT_figures','destination')},failure=r.get('failure.json',{}).get('value',{}).get('reason'),progress=r.get('progress.json',{}).get('value'),logs=r.get('logs')),ensure_ascii=False))
