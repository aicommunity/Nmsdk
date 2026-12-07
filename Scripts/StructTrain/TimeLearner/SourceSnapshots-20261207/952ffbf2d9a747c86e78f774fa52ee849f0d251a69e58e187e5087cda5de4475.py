from pathlib import Path
import os,sys,json,concurrent.futures,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s14=r'''from pathlib import Path
import sys,json,datetime
B=Path('C:/Projects/TimeLearnerWorker');C=B/'controls/classic-rs-quarter-budget32-cold-win14-20261201';O=B/'jobs'/C.name;sys.path.insert(0,str(B/'source-generated-catalogue-20261130'))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();owner=json.loads((C/'owner.json').read_bytes())if(C/'owner.json').is_file()else None
files={}
for p in [C/'failure.json',C/'startup-failure.json',C/'progress.json',O/'failure.json',O/'terminal.json',O/'declaration-tests.json',O/'cold-start-accepted.json']:
 if p.is_file():
  v=json.loads(p.read_bytes());files[str(p.relative_to(B))]=v
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),task=task('TimeLearner-'+C.name),owner=owner,owner_live=live(api,k,owner)if owner else None,files=files)))
'''
s8=r'''from pathlib import Path
import sys,json,datetime
B=Path('D:/Projects/TimeLearnerWorker');S=B/'jobs/branch-ns-asymrm-C1nF-Cquarter-cold-pair-win8-20261201';C=B/'controls'/S.name;A=B/'source-report-cache-timing-4188fa7749db-20261201';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();audit=B/'jobs/branch-ns-cpair-full-audit-cohort-win8-20261201';cases={}
for role in ['asymrm_c1nf','tau_h0_cquarter']:
 N=S/role/'train/native';ex=json.loads((N/'execution.json').read_bytes());p=N/ex['package_path'];a=json.loads((audit/role/'full-primary-audit.json').read_bytes())
 cases[role]=dict(execution=file_record(N/'execution.json'),package=file_record(p),model_revision=ex['model_revision'],training_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'],full_audit=file_record(audit/role/'full-primary-audit.json'),package_digest_verified=a['training_audit']['package_digest_verified'],audit_terminal=file_record(audit/role/'terminal.json'))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),runtime=file_record(S/'native-runtime.json'),cases=cases,source_controller_live=live(api,k,json.loads((C/'owner.json').read_bytes())),audit_controller_live=live(api,k,json.loads((audit/'owner.json').read_bytes())))))
'''
tasks=[('Win14-Rs32-initial-20261201','14',s14,'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),('Win8-audited-Ns-Cpair-source-20261201','8',s8,'C:/Python313/python.exe -X utf8')]
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 fs={pool.submit(remote,n,ip,s,py=py,timeout=90):n for n,ip,s,py in tasks}
 for f in concurrent.futures.as_completed(fs):
  try:print(json.dumps(f.result(),ensure_ascii=False))
  except Exception as e:print(fs[f],repr(e))
