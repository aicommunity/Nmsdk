from pathlib import Path
import os,sys,json,hashlib,subprocess,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(R),str(T)]
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from tl_remote_api_20261130 import control_dispatch
job='Jump12-Windows-cadence-v2-admission8-20261202';D=T/(job+'-controls');D.mkdir();head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
prefixes=['Scripts/StructTrain/TimeLearner/windows_parallel_frozen_cadence.py','Scripts/StructTrain/TimeLearner/tests/test_windows_parallel_frozen_cadence.py']
for n in ['Scripts/__init__.py','Scripts/StructTrain/__init__.py','Scripts/StructTrain/TimeLearner/__init__.py','Scripts/StructTrain/TimeLearner/tests/__init__.py']:
 p=subprocess.run(['git','-C',str(R),'cat-file','-e',head+':'+n],capture_output=True)
 if p.returncode==0:prefixes.append(n)
p=build_projection(R,head,prefixes,D/'source.pack');p['pack']['path']='source.pack';(D/'projection.json').write_text(json.dumps(p,indent=2),'utf8')
worker='''from pathlib import Path
import sys,os,json,time,traceback,shutil
request=Path(sys.argv[1]).resolve(strict=True);C=request.parent;q=json.loads(request.read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.dont_write_bytecode=True;sys.path.insert(0,q['bootstrap_actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
def require(v,why):
 if not v:raise ValueError(why)
require(C==B/'requests'/q['job_id']and not O.exists()and not A.exists(),'admission_owned_fresh_paths');O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
log=(O/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None;started=time.monotonic()
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'admission_worker_changed')
 while True:
  require(time.monotonic()-started<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'admission_wait_or_cancel')
  require(shutil.disk_usage(B).free>=32*1024**3+q['maximum_output_bytes'],'admission_initial_disk')
  try:
   lease=pool.reserve(q['job_id'],[dict(path=str(O),access='write'),dict(path=str(A),access='write'),dict(path=str(C),access='read')],demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=q['maximum_output_bytes']),ttl_seconds=1200);break
  except ReservationError as e:
   if str(e)not in ('reservation_capacity_exhausted','reservation_resource_conflict'):raise
  time.sleep(5)
 write(O/'reservation.json',lease);restored=restore_repository(A,load(C/'projection.json'),C);require(restored['commit']==q['actor_commit'],'admission_source_commit');write(O/'source.json',restored);before=_source_snapshot(A,q['actor_commit'])
 py=dict(schema_version=2,source_closure=dict(kind='Windows_cadence_admission_policy_checks_on_Linux',actor=q['actor_commit']),executable=file_record(Path(sys.executable)),app_ini=file_record(request),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='Python admission contract, no Windows or model execution'))
 py['runtime_identity']=runtime_content_identity(py);py['runtime_fingerprint']=digest_json(py['runtime_identity'])
 def guard(_):
  require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)+_allocated_output_bytes(A)<=q['maximum_output_bytes'],'admission_disk_or_output');pool.heartbeat(lease['token'],ttl_seconds=1200)
 result=execute(py,['-B',str(C/'test_runner.py'),str(request),str(O)],A,O/'process',300,memory_bytes=512*1024**2,tasks=64,monitor=guard)
 require(result['execution']=='completed'and result['all_processes_closed'],'admission_tests_process_failed')
 t=load(O/'tests.json');require(t['testsRun']==8 and t['expected_tests']==8 and t['skipped']==t['failures']==t['errors']==0,'admission_tests_not_exact_eight')
 require(_source_snapshot(A,q['actor_commit'])==before,'admission_source_changed')
 write(O/'terminal.json',dict(execution='completed',tests=file_record(O/'tests.json'),process_result=file_record(O/'process/result.json'),source=restored,source_commit=q['actor_commit'],full_Windows_native_cohort_verified=False,new_Native_calls=0,existing_jobs_changed=False))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));raise
finally:
 if lease is not None and(not(O/'process/contained/request.json').exists()or inspect(O/'process/contained')['all_processes_closed']):pool.release(lease['token'],note='Admission contract tests closed, no Native launched')
'''
runner='''from pathlib import Path
import sys,json,unittest
q=json.loads(Path(sys.argv[1]).read_bytes());O=Path(sys.argv[2]);sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_windows_parallel_frozen_cadence'))
v=dict(testsRun=r.testsRun,expected_tests=8,skipped=len(r.skipped),failures=len(r.failures),errors=len(r.errors),new_Native_calls=0)
with (O/'tests.json').open('x')as f:json.dump(v,f,indent=2)
if not(r.testsRun==8 and not(r.skipped or r.failures or r.errors)):raise SystemExit(1)
'''
for name,source in [('worker.py',worker),('test_runner.py',runner)]:
 ast.parse(source,feature_version=(3,10));(D/name).write_text(source,'utf8')
q=dict(kind='timelearner_Windows_cadence_v2_admission_policy_acceptance',schema_version=1,base='/home/user/Nmsdk-experiments',job_id=job,unit='timelearner-'+job,actor='/home/user/Nmsdk-experiments/operators/Windows-cadence-admission-'+head[:12]+'-20261202',actor_commit=head,bootstrap_actor='/home/user/Nmsdk-experiments/operators/frozen-cadence-91d2b4f25720-20261201',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),maximum_wait_seconds=3600,maximum_output_bytes=256*1024**2,expected_tests=8,new_Native_calls=0,full_Windows_native_cohort_verified=False)
(D/'request.json').write_text(json.dumps(q,indent=2),'utf8');r=control_dispatch('12',q['base'],job,D,memory=512*1024**2,wall=4200)
v=dict(request=q,launch=r,projection=dict(commit=head,selected_files=p['selected_files'],pack=p['pack']));(T/'tl-Windows-cadence-admission8-dispatch-20261202.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v,ensure_ascii=False))
