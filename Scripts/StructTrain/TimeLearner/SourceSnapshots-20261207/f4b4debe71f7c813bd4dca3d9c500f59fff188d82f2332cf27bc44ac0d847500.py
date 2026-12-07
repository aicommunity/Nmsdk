from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess,hashlib,datetime
B=Path(BASE);rows=[]
for j in JOBS:
 O=B/'readbacks'/j;C=B/'requests'/j;row=dict(job=j,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True),files={})
 for name in ['terminal.json','failure.json','launch-failure.json','tests.json','progress.json']:
  p=O/name
  if p.is_file():
   raw=p.read_bytes();v=json.loads(raw);v={k:x for k,x in v.items()if k not in ['log','rows','receipt','traceback']};row['files'][name]=dict(file=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),value=v)
 if (C/'.git').is_dir():row['control_commit']=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip()
 row['case_results']=len(list(O.glob('*-result.json')))if O.exists()else 0
 rows.append(row)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=rows)))
'''
tasks=[('M40','17','/media/user/Data/TimeLearnerRefactor',['M40-portable-cadence-actor-ce8ec986e414-20261201','classic-rs-tau-cquarter-cadence32-m40-20261201']),('Jump12','12','/home/user/Nmsdk-experiments',['Jump12-BranchRs-fourth-reset-pair-four-primary-20261201','branch-rs-tau-cquarter-cadence32-jump12-20261201']),('Worker4','4','/home/user/Nmsdk-experiments',['Worker4-ClassicNs-AsymRm-Cpair-stopped-model-recognition-20261201-r2']),('Elder','11','/home/user/timelearner-refactor',['Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r8'])]
with concurrent.futures.ThreadPoolExecutor(4)as pool:
 for n,f in [(n,pool.submit(remote,n+'-delivery-campaigns-cycle7-20261201',ip,s.replace('BASE',repr(b)).replace('JOBS',repr(jobs))))for n,ip,b,jobs in tasks]:
  try:print(json.dumps(dict(worker=n,result=f.result())))
  except Exception as e:print(json.dumps(dict(worker=n,error=repr(e))))
