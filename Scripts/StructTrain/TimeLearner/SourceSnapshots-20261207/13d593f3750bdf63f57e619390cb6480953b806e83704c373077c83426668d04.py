from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import subprocess,json,datetime
B=Path(BASE);rows=[]
for j in JOBS:
 S=B/'readbacks'/j;row=dict(job=j,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState'],text=True),files={})
 for name in ['failure.json','terminal.json','progress.json','retained-confirmation-production-audit.json','experiment-declaration.json']:
  p=S/name
  if p.is_file():
   v=json.loads(p.read_bytes())
   if name=='retained-confirmation-production-audit.json':v=dict(frozen_model_verified=v['frozen_model_verified'],counts=v['metrics']['pooled_counts'],native_execution_verified=v['native_execution_verified'])
   row['files'][name]=v
 rows.append(row)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=rows)))
'''
tasks=[('M40','17','/media/user/Data/TimeLearnerRefactor',['M40-ClassicRs-TauCquarter-frozen-after-observer-stop-20261201-r2','M40-ClassicRs-COn-24-independent-primary-reader-20261201-r5']),('Jump12','12','/home/user/Nmsdk-experiments',['Jump12-BranchRs-candidate24-actual-stopped-DATA-recognition-20261201']),('Worker4','4','/home/user/Nmsdk-experiments',['Worker4-ClassicNs-AsymRm-C1nF-Cquarter-cold-pair-20261201','Worker4-ClassicNs-AsymRm-Cpair-full-primary-audit-20261201','Worker4-ClassicNs-AsymRm-Cpair-stopped-model-recognition-20261201'])]
with concurrent.futures.ThreadPoolExecutor(3)as pool:
 for n,f in [(n,pool.submit(remote,n+'-delivery-primary-final-cycle2-20261201',ip,s.replace('BASE',repr(b)).replace('JOBS',repr(jobs)),timeout=90))for n,ip,b,jobs in tasks]:
  try:print(json.dumps(dict(worker=n,result=f.result())))
  except Exception as e:print(json.dumps(dict(worker=n,error=repr(e))))
