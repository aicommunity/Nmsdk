from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import subprocess,json,datetime,hashlib
B=Path(BASE);rows=[]
for j in JOBS:
 S=B/'readbacks'/j;row=dict(job=j,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True),files={})
 for name in ['failure.json','terminal.json','progress.json']:
  p=S/name
  if p.is_file():
   raw=p.read_bytes();v=json.loads(raw);v={k:x for k,x in v.items()if k in ['reason','execution','counts','cases','catalogue','new_Native_calls','new_Train','new_threshold_selection','original_training_outcome','UTC','phase','profile_id','completed_cases','order_index','reset_policy','target_position','target_predecessor','threshold','model_revision','complete_observations','first_trial_preintervention_response_preserved','original_fourth_necessary_for_any_response_disproved','repeated_target_response_preserved']}
   row['files'][name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),value=v)
 N=S/'holdout/native'
 if N.is_dir():row['recorded_trials']=len(list(N.glob('trial-*.json')))
 rows.append(row)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=rows)))
'''
tasks=[('M40','17','/media/user/Data/TimeLearnerRefactor',['M40-ClassicRs-TauCquarter-predeclared-M4-480ms-panel-20261201','M40-BranchRs-actual-DATA-24-independent-gallery-20261201','M40-ClassicRs-TauCquarter-predeclared-M4-480ms-panel-20261201-primary']),('Jump12','12','/home/user/Nmsdk-experiments',['Jump12-BranchRs-actual-DATA-predeclared-M4-480ms-panel-20261201','Jump12-BranchRs-actual-DATA-predeclared-M4-480ms-panel-20261201-primary','Jump12-BranchRs-actual-DATA-fourth-reset-two-orders-20261201']),('Worker4','4','/home/user/Nmsdk-experiments',['Worker4-ClassicNs-AsymRm-Cpair-stopped-model-recognition-20261201-r2']),('Elder','11','/home/user/timelearner-refactor',['Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r8'])]
with concurrent.futures.ThreadPoolExecutor(4)as pool:
 for n,f in [(n,pool.submit(remote,n+'-delivery-cycle5-20261201',ip,s.replace('BASE',repr(b)).replace('JOBS',repr(jobs)),timeout=60))for n,ip,b,jobs in tasks]:
  try:print(json.dumps(dict(worker=n,result=f.result())))
  except Exception as e:print(json.dumps(dict(worker=n,error=repr(e))))
