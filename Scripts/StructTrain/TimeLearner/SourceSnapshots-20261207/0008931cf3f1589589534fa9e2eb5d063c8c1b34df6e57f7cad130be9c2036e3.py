from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,datetime
B=Path(BASE);rows=[]
for j in JOBS:
 S=B/'readbacks'/j;row=dict(job=j,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result'],text=True),files={})
 for name in ['terminal.json','failure.json','progress.json']:
  p=S/name
  if p.is_file():row['files'][name]=json.loads(p.read_bytes())
 if 'recognition' in j:
  for pid in ['asymrm_c1nf','tau_h0_cquarter']:
   for phase in ['confirmation','frozen-test']:
    p=S/pid/(phase+'-result.json')
    if p.is_file():
     v=json.loads(p.read_bytes());row['files'][pid+'/'+phase]={k:v[k]for k in ['counts','model_revision','threshold','native_execution','complete_windows']}
 rows.append(row)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=rows)))
'''
tasks=[('M40','17','/media/user/Data/TimeLearnerRefactor',['M40-ClassicRs-AsymRm-Cpair-stopped-model-recognition-20261201-r2','M40-ClassicRs-COn-24-independent-primary-reader-20261201']),('Jump12','12','/home/user/Nmsdk-experiments',['Jump12-BranchRs-candidate24-timeout-primary-recovery-20261201'])]
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for n,f in [(n,pool.submit(remote,n+'-primary-new-terminal-cycle2-20261201',ip,s.replace('BASE',repr(b)).replace('JOBS',repr(jobs))))for n,ip,b,jobs in tasks]:
  try:print(json.dumps(dict(worker=n,result=f.result())))
  except Exception as e:print(json.dumps(dict(worker=n,error=repr(e))))
