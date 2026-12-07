from pathlib import Path
import os,sys,json,concurrent.futures
sys.path.insert(0,str(Path(os.environ['TEMP'])));from tl_remote_api_20261130 import remote
linux=r'''from pathlib import Path
import json,subprocess,datetime,hashlib
B=Path(BASE);jobs=JOBS;rows=[]
for job in jobs:
 roots=[B/'readbacks'/job,B/'readbacks'/(job+'-prepare')];row=dict(job=job,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+job+'.service','-p','MainPID','-p','ActiveState','-p','SubState'],text=True),files={})
 for root in roots:
  if not root.is_dir():continue
  for name in ['failure.json','terminal.json','progress.json','tests.json','test-progress.txt','test-process-result.json']:
   p=root/name
   if not p.is_file():continue
   raw=p.read_bytes();v=json.loads(raw)if name.endswith('.json')else raw.decode('utf8',errors='replace')[-2500:]
   if isinstance(v,dict):v={k:x for k,x in v.items()if k not in['receipt','proof','source_closure','tests']}
   row['files'][str(p.relative_to(B))]=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),value=v)
 rows.append(row)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=rows)))
'''
tasks=[('M40','17','/media/user/Data/TimeLearnerRefactor',['M40-ClassicRs-AsymRm-C1nF-Cquarter-cold-pair-20261201','M40-ClassicRs-AsymRm-Cpair-full-primary-audit-20261201','M40-ClassicRs-AsymRm-Cpair-stopped-model-recognition-20261201']),('Elder','11','/home/user/timelearner-refactor',['Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r8']),('Jump12','12','/home/user/Nmsdk-experiments',['Jump12-BranchRs-TauH0-Cquarter-candidate24-cold-20261201','Jump12-BranchRs-candidate24-full-primary-audit-20261201','Jump12-BranchRs-candidate24-actual-model-recognition-20261201']),('Worker4','4','/home/user/Nmsdk-experiments',['Worker4-ClassicNs-AsymRm-C1nF-Cquarter-cold-pair-20261201','Worker4-ClassicNs-AsymRm-Cpair-full-primary-audit-20261201','Worker4-ClassicNs-AsymRm-Cpair-stopped-model-recognition-20261201'])]
with concurrent.futures.ThreadPoolExecutor(4)as pool:
 values=[(name,pool.submit(remote,name+'-scientific-phase-LT-priority-20261201',ip,linux.replace('BASE',repr(base)).replace('JOBS',repr(jobs))))for name,ip,base,jobs in tasks]
 for name,f in values:
  try:print(json.dumps(dict(worker=name,result=f.result()),indent=2))
  except Exception as e:print(json.dumps(dict(worker=name,error=repr(e))))
