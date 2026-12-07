from pathlib import Path
import os,sys,json,concurrent.futures,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)];from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import sys,json,datetime,subprocess
B=Path(BASE);j=JOB;O=B/'readbacks'/j;C=B/'requests'/j;sys.path.insert(0,str(B/'operators'/ACTOR))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
progress=json.loads((O/'progress.json').read_bytes());P=Path(progress['calculation_output'])/progress['phase']/'run/process/contained'
assert (P/'owned-unit.json').is_file()
group=inspect(P);assert group['execution']=='running'and group['all_processes_closed']is False
out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),job=j,unit=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True),control_commit=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip(),declaration=file_record(O/'declaration.json'),declared_conditions_git_file=file_record(C/'declared-conditions.json'),progress=progress,native_group=group,completed_cases=len(list(O.glob('*-result.json'))),all_32_results_pending=True,source_tests='FrozenCadenceLive-20261201.json')
print(json.dumps(out))
'''
tasks=[('Jump12','12','/home/user/Nmsdk-experiments','branch-rs-tau-cquarter-cadence32-jump12-20261201','frozen-cadence-91d2b4f25720-20261201'),('M40','17','/media/user/Data/TimeLearnerRefactor','classic-rs-tau-cquarter-cadence32-m40-20261201','frozen-cadence-ce8ec986e414-20261201')]
rows={}
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for n,f in [(n,pool.submit(remote,n+'-cadence-native-started-cycle7-20261201',ip,s.replace('BASE',repr(b)).replace('JOB',repr(j)).replace('ACTOR',repr(a))))for n,ip,b,j,a in tasks]:rows[n]=f.result()
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
value=dict(kind='timelearner_six_native_current_observation',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),cadence_live=rows,fleet=json.loads((T/'tl-fleet-current-20261201-cycle7-final.json').read_bytes()),full_goal_complete=False,full_mode_matrix_accepted=False,training_and_threshold_unchanged=True)
print(write_json_record(R/'Docs/StructTrain/TimeLearner/FrozenCadenceStarted-20261201.json',value,output_root=R)['file'])
