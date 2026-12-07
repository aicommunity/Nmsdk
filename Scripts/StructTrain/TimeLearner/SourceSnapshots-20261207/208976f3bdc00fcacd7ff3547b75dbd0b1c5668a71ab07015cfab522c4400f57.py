from pathlib import Path
import os,sys,json,concurrent.futures,datetime
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
linux=r'''from pathlib import Path
import json,subprocess,datetime,hashlib
B=Path(BASE);rows=[]
for j in JOBS:
 row=dict(job=j,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','SubState'],text=True),files={})
 for root in [B/'readbacks'/j,B/'readbacks'/(j+'-prepare')]:
  for name in ['failure.json','terminal.json','progress.json','test-progress.txt']:
   p=root/name
   if not p.is_file():continue
   raw=p.read_bytes();assert len(raw)<2*1024**2
   v=json.loads(raw)if p.suffix=='.json'else raw.decode('utf8',errors='replace')[-1600:]
   if isinstance(v,dict):v={k:x for k,x in v.items()if k not in ['source_closure','tests','proof']}
   row['files'][str(p.relative_to(B))]=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),value=v)
 rows.append(row)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=rows)))
'''
windows=r'''from pathlib import Path
import json,datetime,hashlib,subprocess
B=Path(BASE);rows=[]
for j in JOBS:
 row=dict(job=j,files={})
 for root in [B/'controls'/j,B/'jobs'/j,B/'readbacks'/j]:
  for name in ['failure.json','terminal.json','progress.json','controller-terminal.json','gallery-terminal.json','owner.json','process-result.json']:
   p=root/name
   if not p.is_file():continue
   raw=p.read_bytes();assert len(raw)<2*1024**2;v=json.loads(raw);v={k:x for k,x in v.items()if k not in ['source_closure','tests','proof','receipt']}
   row['files'][str(p.relative_to(B))]=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),value=v)
 rows.append(row)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=rows)))
'''
tasks=[('Elder','11','/home/user/timelearner-refactor',['Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r8'],None),('M40','17','/media/user/Data/TimeLearnerRefactor',['M40-ClassicRs-AsymRm-Cpair-full-primary-audit-20261201-r2','M40-ClassicRs-AsymRm-Cpair-stopped-model-recognition-20261201-r2'],None),('Jump12','12','/home/user/Nmsdk-experiments',['Jump12-BranchRs-TauH0-Cquarter-candidate24-cold-20261201','Jump12-BranchRs-candidate24-full-primary-audit-20261201','Jump12-BranchRs-candidate24-actual-model-recognition-20261201'],None),('Worker4','4','/home/user/Nmsdk-experiments',['Worker4-ClassicNs-AsymRm-C1nF-Cquarter-cold-pair-20261201','Worker4-ClassicNs-AsymRm-Cpair-full-primary-audit-20261201','Worker4-ClassicNs-AsymRm-Cpair-stopped-model-recognition-20261201'],None),('Win14','14','C:/Projects/TimeLearnerWorker',['classic-rs-roundrobin-q4-cold-win14-20261201-r2'],'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'),('Win8','8','D:/Projects/TimeLearnerWorker',['win8-report-cache-timing-proof-archive-20261201'],'C:/Python313/python.exe')]
with concurrent.futures.ThreadPoolExecutor(6)as pool:
 fs=[(n,pool.submit(remote,n+'-main-scientific-cycle2-20261201',ip,(windows if py else linux).replace('BASE',repr(b)).replace('JOBS',repr(js)),py or'python3',90))for n,ip,b,js,py in tasks]
 for n,f in fs:
  try:print(json.dumps(dict(worker=n,result=f.result())))
  except Exception as e:print(json.dumps(dict(worker=n,error=repr(e))))
