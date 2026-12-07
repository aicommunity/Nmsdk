from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import subprocess,json,datetime,hashlib,shutil
B=Path(BASE);rows=[]
def record(p):
 p=Path(p);raw=p.read_bytes();return dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
for j in JOBS:
 S=B/'readbacks'/j;row=dict(job=j,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True),files={})
 for name in ['failure.json','terminal.json','progress.json']:
  p=S/name
  if p.is_file():
   v=json.loads(p.read_bytes());v={k:x for k,x in v.items()if k in ['reason','execution','counts','cases','catalogue','new_Native_calls','new_Train','new_threshold_selection','original_training_outcome','UTC','phase','profile_id','completed_cases','order_index','reset_policy','target_position','target_predecessor','threshold','model_revision','complete_observations','first_trial_preintervention_response_preserved','original_fourth_necessary_for_any_response_disproved','repeated_target_response_preserved']}
   row['files'][name]=dict(file=record(p),value=v)
 rows.append(row)
bound={}
for key,path in BINDINGS.items():
 p=Path(path);bound[key]=record(p)
 if key in ['source_catalogue','runtime']:
  v=json.loads(p.read_bytes());bound[key]['projection']={k:x for k,x in v.items()if k in ['kind','schema_version','original_training_outcome','source_training_outcome','execution','validity','operation','executable','native_execution_verified','training_completion_verified']}
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=rows,bindings=bound,output_devices={str(p):dict(free=shutil.disk_usage(p).free,device=Path(p).stat().st_dev)for p in [B,Path('/home/user')]})))
'''
tasks=[('M40','17','/media/user/Data/TimeLearnerRefactor',['M40-Classic-Branch-new-negative-panels-16-gallery-20261201'],dict(source_manifest='/media/user/Data/TimeLearnerRefactor/readbacks/M40-ClassicRs-TauCquarter-frozen-after-observer-stop-20261201-r2/frozen-test/run-manifest.json',runtime='/media/user/Data/TimeLearnerRefactor/requests/classic-rs-asymrm-cpair-m40-20261130/runtime.json',model='/media/user/Data/TimeLearnerRefactor/readbacks/M40-ClassicRs-AsymRm-Cpair-stopped-model-recognition-20261201-r2-tau_h0_cquarter-threshold/native/model.json',source_catalogue='/media/user/Data/Nmsdk-StructTrainExpArchive/experiments/2026-12-01/M40-ClassicRs-TauCquarter-24-primary-and-gallery-20261201.json')),('Jump12','12','/home/user/Nmsdk-experiments',[],dict(source_manifest='/home/user/Nmsdk-experiments/readbacks/Jump12-BranchRs-candidate24-actual-stopped-DATA-recognition-20261201/recovered_actual_model/frozen-test/run-manifest.json',runtime='/home/user/Nmsdk-experiments/requests/stockgen-ns-classic-baseline-jump12-20261130/runtime.json',model='/home/user/Nmsdk-experiments/readbacks/Jump12-BranchRs-candidate24-actual-stopped-DATA-recognition-20261201-recovered_actual_model-threshold/native/model.json',source_catalogue='/mnt/disk4tb/Nmsdk-StructTrainExpArchive/experiments/2026-12-01/Jump12-BranchRs-candidate24-actual-DATA-24-primary-20261201.json')),('Worker4','4','/home/user/Nmsdk-experiments',['Worker4-ClassicNs-AsymRm-Cpair-stopped-model-recognition-20261201-r2'],{}),('Elder','11','/home/user/timelearner-refactor',['Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r8'],{})]
with concurrent.futures.ThreadPoolExecutor(4)as pool:
 pending=[(n,pool.submit(remote,n+'-delivery-cadence-cycle7-20261201',ip,s.replace('BASE',repr(b)).replace('JOBS',repr(jobs)).replace('BINDINGS',repr(bindings)),timeout=60))for n,ip,b,jobs,bindings in tasks]
 for n,f in pending:
  try:print(json.dumps(dict(worker=n,result=f.result())))
  except Exception as e:print(json.dumps(dict(worker=n,error=repr(e))))
