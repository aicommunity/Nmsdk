from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,datetime,hashlib,subprocess
B=Path(BASE);rows=[]
for job,profiles in JOBS:
 O=B/'readbacks'/job
 for profile in profiles:
  for phase in ['baseline','confirmation','frozen-test']:
   p=O/profile/phase/'run-manifest.json'
   if p.is_file():
    raw=p.read_bytes();assert len(raw)<8*1024**2
    v=json.loads(raw);a=v.get('analysis')or{};m=a.get('metrics')or{}
    rows.append(dict(job=job,profile=profile,phase=phase,manifest=dict(path=str(p),sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw)),execution=v['execution'],validity=v['validity'],frozen_model_verified=a.get('frozen_model_verified'),counts=m.get('pooled_counts'),trial_count=len(m.get('trials',[]))))
 units=[v for v in subprocess.check_output(['systemctl','--user','list-units','--all','--plain','--no-legend','timelearner-*candidate24*recognition*'],text=True).splitlines()]
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),phases=rows,candidate24_recognition_units=units)))
'''
tasks=[('Jump12','12','/home/user/Nmsdk-experiments',[('Jump12-BranchRs-candidate24-actual-stopped-DATA-recognition-20261201',['recovered_actual_model'])]),('Worker4','4','/home/user/Nmsdk-experiments',[('Worker4-ClassicNs-AsymRm-Cpair-stopped-model-recognition-20261201-r2',['asymrm_c1nf','tau_h0_cquarter'])])]
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for n,f in [(n,pool.submit(remote,n+'-closed-recognition-phases-cycle4-20261201',ip,s.replace('BASE',repr(b)).replace('JOBS',repr(jobs)),timeout=60))for n,ip,b,jobs in tasks]:
  try:print(json.dumps(dict(worker=n,result=f.result())))
  except Exception as e:print(json.dumps(dict(worker=n,error=repr(e))))
