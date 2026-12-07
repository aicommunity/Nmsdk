from pathlib import Path
import os,sys,json,concurrent.futures,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)];from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import os,sys,json,datetime,subprocess
B=Path(BASE);j=JOB;O=B/'readbacks'/j;C=B/'requests'/j;sys.path.insert(0,str(B/'operators'/ACTOR))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
rows={}
for n in ['terminal.json','tests.json']:
 p=B/'readbacks'/PREPARATION/n;rows[n]=dict(file=file_record(p),value=json.loads(p.read_bytes()))
v=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),job=j,source_tests=rows,unit=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True),control_commit=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip(),campaign=file_record(C/'campaign.json'),main_pool=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect()['reserved'],native_group=None)
if (O/'declaration.json').is_file():v['declaration']=file_record(O/'declaration.json');v['declared_conditions_git_file']=file_record(C/'declared-conditions.json')
if (O/'progress.json').is_file():
 progress=json.loads((O/'progress.json').read_bytes());v['progress']=progress;P=Path(progress['calculation_output'])/progress['phase']/'run/process/contained'
 if (P/'owned-unit.json').is_file():v['native_group']=inspect(P)
if VOLUME:v['separate_volume_pool']=Reservations.open_existing(B/VOLUME).inspect()['reserved']
print(json.dumps(v))
'''
tasks=[('Jump12','12','/home/user/Nmsdk-experiments','branch-rs-tau-cquarter-cadence32-jump12-20261201','frozen-cadence-91d2b4f25720-20261201','Jump12-portable-cadence-actor-91d2b4f25720-20261201',None),('M40','17','/media/user/Data/TimeLearnerRefactor','classic-rs-tau-cquarter-cadence32-m40-20261201','frozen-cadence-ce8ec986e414-20261201','M40-portable-cadence-actor-ce8ec986e414-20261201','resource-reservations-cadence-os.sqlite3')]
result={}
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 pending=[(n,pool.submit(remote,n+'-cadence-actual-admission-cycle7-20261201',ip,s.replace('BASE',repr(b)).replace('JOB',repr(j)).replace('ACTOR',repr(a)).replace('PREPARATION',repr(p)).replace('VOLUME',repr(v))))for n,ip,b,j,a,p,v in tasks]
 for n,f in pending:
  result[n]=f.result();r=result[n];print(json.dumps(dict(worker=n,source_tests_run=r['source_tests']['tests.json']['value']['testsRun'],skipped=r['source_tests']['tests.json']['value']['skipped'],control_commit=r['control_commit'],native_execution=r['native_group']['execution']if r['native_group']else'preparing',native_group_closed=r['native_group']['all_processes_closed']if r['native_group']else None,main_pool=r['main_pool'],separate_volume_pool=r.get('separate_volume_pool'))))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
print(write_json_record(R/'Docs/StructTrain/TimeLearner/FrozenCadenceLive-20261201.json',dict(kind='timelearner_frozen_cadence_live_groups',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),workers=result,prior_probe='FrozenCadenceAdmission-20261201.json',prior_null_group_is_not_process_closure_or_preparation_evidence=True,current_probe_uses_existing_owned_unit_binding_only=True,all_32_scientific_results_pending=True,full_mode_matrix_accepted=False,goal_scope_unchanged=True),output_root=R)['file'])
