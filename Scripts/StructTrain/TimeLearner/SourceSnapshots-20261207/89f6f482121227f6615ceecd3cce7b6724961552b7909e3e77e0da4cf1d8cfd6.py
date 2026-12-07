from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,subprocess,datetime
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/frozen-cadence-91d2b4f25720-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
J='Jump12-observer-functional-baseline16-20261202';O=B/'readbacks'/J;C=B/'requests'/J;t=json.loads((O/'terminal.json').read_bytes())
assert t['execution']=='completed'and t['assertion_status']=='passed'and t['observed_tests']==16
for key in['native_gate','junit']:assert file_record(Path(t[key]['path']))==t[key]
jobs={}
for job in['Jump12-observer-sdk-pair-20261202','Jump12-BranchRs-balanced-long16-Data2-full-primary-20261202']:
 D=B/'requests'/job;P=B/'readbacks'/job;state=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show','timelearner-'+job+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True).splitlines());files={}
 for f in[D/'source-selection-tests.json',D/'startup-or-operation-failure.json',P/'failure.json',P/'terminal.json']:
  if f.is_file():files[f.name]=dict(record=file_record(f),value={k:x for k,x in json.loads(f.read_bytes()).items()if k not in['cases','trials','results']})
 jobs[job]=dict(state=state,request=file_record(D/'request.json'),control_commit=subprocess.check_output(['git','-C',str(D),'rev-parse','HEAD'],text=True).strip(),files=files)
pool=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect();selected=[dict(job_id=l['job_id'],state=l['state'],demands=l.get('demands'))for l in pool['leases']if l['job_id']in[J,*jobs]]
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),baseline_terminal=dict(record=file_record(O/'terminal.json'),value=t),baseline_control_commit=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip(),jobs=jobs,current_reservations=dict(capacity=pool['capacity'],reserved=pool['reserved'],selected_leases=selected),new_Native_calls=0)))
'''
v=remote('observer-baseline-and-longarchive-receipts-20261202','12',s,timeout=60)
(T/'tl-observer-baseline-and-longarchive-receipts-20261202.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8')
D=R/'Docs/StructTrain/TimeLearner';p=D/'NativeObserverBaselineAndPair-20261202.json';assert not p.exists();p.write_text(json.dumps(dict(kind='timelearner_observer_baseline_and_pair_progress',schema_version=1,**v,candidate_PulseLib='d7b723a42353f0f2b206948b74ab950ecff6429f',experimental_baseline_root='c9729a33ddd5f50b1e94e28649b60780d72aa0cb',experimental_candidate_root='b6692220d6f784664e93ffa1891c8e8fe0a76249',experimental_root_branches_are_not_integration_targets=True,candidate_accepted=False,whole_burst_480ms_AB_pending=True,source_old_runtime_not_changed=True,scientific_verdict=None),ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print(json.dumps(dict(observed_baseline_tests=v['baseline_terminal']['value']['observed_tests'],jobs={j:x['state']for j,x in v['jobs'].items()},reservations=v['current_reservations']),ensure_ascii=False))
