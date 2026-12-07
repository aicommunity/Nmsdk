from pathlib import Path
import os,sys,json,datetime,concurrent.futures,ast
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)]
from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime,subprocess
B=Path(BASE);C=B/'controls'/JOB;O=B/'jobs'/C.name;A=B/ACTOR;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,task,live
from Scripts.StructTrain.TimeLearner.runtime import file_record
api,k=_kernel();q=json.loads((C/'request.json').read_bytes());owner=json.loads((C/'owner.json').read_bytes());native=[]
for p in O.glob('*/process/owned-process.json'):
 v=json.loads(p.read_bytes());native.append(dict(owner=file_record(p),identity=v,live=live(api,k,v)))
files={}
for p in [C/'progress.json',O/'declaration-tests.json',O/'cold-start-accepted.json',O/'terminal.json',O/'failure.json']+list(O.glob('*/terminal.json'))+list(O.glob('*/projection.json')):
 if p.is_file():files[str(p.relative_to(B))]=dict(file=file_record(p),value=json.loads(p.read_bytes()))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),job=JOB,control_commit=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True,creationflags=subprocess.CREATE_NO_WINDOW).strip(),request=file_record(C/'request.json'),source_root_commit=q['source_root_commit'],actor_commit=q['actor_commit'],runtime=q['runtime'],controller=dict(identity=owner,live=live(api,k,owner),task=task('TimeLearner-'+C.name)),native_groups=native,files=files)))
'''
tasks=[('Win14','14','C:/Projects/TimeLearnerWorker','classic-rs-quarter-budget32-cold-win14-20261201','source-generated-catalogue-20261130','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),('Win8','8','D:/Projects/TimeLearnerWorker','branch-ns-cpair-recognition-win8-20261201-r2','source-report-cache-timing-4188fa7749db-20261201','C:/Python313/python.exe -X utf8')]
workers={}
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 fs={pool.submit(remote,n+'-scientific-cohort-evidence-20261201',ip,s.replace('BASE',repr(b)).replace('JOB',repr(j)).replace('ACTOR',repr(a)),py=py,timeout=60):n for n,ip,b,j,a,py in tasks}
 for f in concurrent.futures.as_completed(fs):
  n=fs[f];workers[n]=f.result();print(n,dict(controller_live=workers[n]['controller']['live'],live_Native=sum(x['live']for x in workers[n]['native_groups'])))
original=json.loads(json.loads((T/'tl-cycle-Win8-Ns-recognition-unstarted-closure-20261201-20261130.json').read_bytes())['stdout'])
fleet=json.loads((T/'tl-fleet-science-after-parallel-20261201-a2.json').read_bytes())
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
dest=R/'Docs/StructTrain/TimeLearner/GoalProgress-20261201-WindowsScientificCohorts.json'
print(json.dumps(write_json_record(dest,dict(kind='timelearner_scientific_work_after_parallel_validation',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),workers=workers,unstarted_preparation_failure_preserved=original,
 fleet_snapshot=fleet,all_scientific_cases_completed=False,whole_plan_complete=False,scientific_verdict=None),output_root=dest.parent)['file']))
