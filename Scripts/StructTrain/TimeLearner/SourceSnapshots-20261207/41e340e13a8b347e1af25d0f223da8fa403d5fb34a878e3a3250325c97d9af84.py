from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
win=r'''from pathlib import Path
import json,subprocess
B=Path('C:/Projects/TimeLearnerWorker');result=[]
for name in ['win14-physical-snapshot-r6-sdk-20261202-r2','sdk-ps-r6-build-20261202-r2','win14-physical-snapshot-r6-sdk-20261202-r2-bootstrap']:
 P=B/'jobs'/name;row=dict(directory=str(P),files=[])
 if P.is_dir():
  row['files']=[p.name for p in P.iterdir()if p.is_file()]
  for filename in ['terminal.json','failure.json','progress.json','result.json','build-result.json']:
   p=P/filename
   if p.is_file()and p.stat().st_size<100000:row[filename]=json.loads(p.read_bytes())
  logs=[p for p in P.iterdir()if p.is_file()and p.name in('bootstrap.log','worker.log')]
  for p in logs:
   with p.open('rb')as f:f.seek(max(0,p.stat().st_size-2500));row[p.name]=f.read().decode('utf8','replace')
 result.append(row)
ps="Get-ScheduledTask -TaskName 'TimeLearner-Win14-physical-snapshot-r6-20261202-r2' | ForEach-Object { $i=$_|Get-ScheduledTaskInfo; [pscustomobject]@{State=[string]$_.State;LastTaskResult=$i.LastTaskResult} } | ConvertTo-Json -Compress"
task=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,text=True,creationflags=0x08000000)
print(json.dumps(dict(jobs=result,task=task.stdout)))
'''
lin=r'''from pathlib import Path
import hashlib,json,subprocess
B=Path(BASE);rows=[]
for job in JOBS:
 O=B/'readbacks'/job;C=B/'requests'/job;q=json.loads((C/'request.json').read_bytes())
 row=dict(job=job,unit=subprocess.run(['systemctl','--user','show',q['unit']+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],capture_output=True,text=True).stdout)
 for name in ['terminal.json','failure.json','progress.json','initial-model-check.json','initial-state-check.json']:
  p=O/name
  if p.is_file()and p.stat().st_size<100000:row[name]=json.loads(p.read_bytes())
 row['csv_files']=len(list(O.glob('train/native/*.csv')))
 rows.append(row)
print(json.dumps(rows))
'''
tasks=[('Win14','14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',win),('M40','17','python3',lin.replace('BASE',repr('/media/user/Data/TimeLearnerRefactor')).replace('JOBS',repr(['M40-ClassicRs-long16-local-SomaLT-gallery-20261202']))),('Jump12','12','python3',lin.replace('BASE',repr('/home/user/Nmsdk-experiments')).replace('JOBS',repr(['classic-rs-cold32-snapshot-r6-jump12-20261202'])))]
def one(t):
 n,ip,py,s=t
 try:return dict(name=n,result=remote('plan-status-1653-'+n+'-20261202',ip,s,py=py))
 except Exception as e:return dict(name=n,error=repr(e))
with ThreadPoolExecutor(max_workers=3)as pool:rows=list(pool.map(one,tasks))
(T/'tl-plan-status-20261202-1653.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:
 if 'error'in r:print(json.dumps(r));continue
 if r['name']=='Win14':
  print(json.dumps(dict(name=r['name'],task=r['result']['task'],jobs=r['result']['jobs']),ensure_ascii=False))
 else:print(json.dumps(r,ensure_ascii=False))
