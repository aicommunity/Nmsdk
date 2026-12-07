from pathlib import Path
import os,sys,json,ast,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
v=json.loads((T/'tl-Worker4-balanced-preflight-inputs-20261202.json').read_bytes());old=v['campaign']
job='Worker4-ClassicNs-balanced-source-gate36-20261202';D=T/(job+'-controls');assert not D.exists();D.mkdir()
runner='''from pathlib import Path
import sys,os,json,unittest
A=Path(sys.argv[1]);O=Path(sys.argv[2]);expected=int(sys.argv[3]);sys.path.insert(0,str(A));sys.dont_write_bytecode=True
os.environ['TIMELEARNER_ITI_SOURCE']=str(O/'fixture')
names=['Scripts.StructTrain.TimeLearner.tests.'+n for n in ('test_linux_parallel_frozen_orders','test_external_disk_reservations','test_parallel_output_budget','test_frozen_physical_order_design')]
suite=unittest.defaultTestLoader.loadTestsFromNames(names);assert not unittest.defaultTestLoader.errors and suite.countTestCases()==expected
r=unittest.TextTestRunner(verbosity=2).run(suite);value=dict(testsRun=r.testsRun,expected_tests=expected,skipped=len(r.skipped),failures=len(r.failures),errors=len(r.errors),new_Native_calls=0)
with(O/'tests.json').open('x')as f:json.dump(value,f,indent=2)
assert r.testsRun==expected and not(r.skipped or r.failures or r.errors),value
'''
worker='''from pathlib import Path
import os,sys,json,hashlib,shutil,time,traceback
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
def require(v,r):
 if not v:raise ValueError(r)
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False)
require(C==B/'requests'/q['job_id']and not O.exists(),'Ns_balanced_fresh_scope')
require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'test_runner.py')['sha256']==q['test_runner_sha256'],'Ns_balanced_control_changed')
O.mkdir();lease=None;pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit'],executable=str(Path(sys.executable).resolve(strict=True))))
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
try:
 require(pool.inspect()['reserved']['slots']==0 and shutil.disk_usage(B).free>=32*1024**3+q['maximum_output_bytes'],'Ns_balanced_actual_admission')
 before=_source_snapshot(A,q['actor_commit'])
 for key in ('source_job','runtime','source_manifest','predecessor_owner'):require(file_record(Path(q[key]['path']))==q[key],'Ns_balanced_input_changed:'+key)
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(O,'write')]],demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=q['maximum_output_bytes']),ttl_seconds=1200)
 fixture=O/'fixture';fixture.mkdir();shutil.copyfile(q['source_job']['path'],fixture/'job.json');shutil.copyfile(q['runtime']['path'],fixture/'runtime.json')
 rt=load(q['runtime']['path']);verify_runtime(rt);require(source_closure(Path(q['sdk_source']))==rt['source_closure'],'Ns_balanced_SDK_changed')
 py=dict(schema_version=2,source_closure=dict(kind='timelearner_balanced_Ns_source_gate',actor=q['actor_commit']),executable=file_record(Path(sys.executable)),app_ini=file_record(C/'request.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={k:os.environ[k]for k in('LD_LIBRARY_PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')if k in os.environ},build_flags=dict(role='Actual DATA declarations and resource checks; no Native'))
 py['runtime_identity']=runtime_content_identity(py);py['runtime_fingerprint']=digest_json(py['runtime_identity'])
 def guard(_):
  require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=q['maximum_output_bytes']and not(C/'cancel.request').exists(),'Ns_balanced_gate_guard');pool.heartbeat(lease['token'],ttl_seconds=1200)
 r=execute(py,['-B',str(C/'test_runner.py'),str(A),str(O),str(q['expected_tests'])],A,O/'process',1800,memory_bytes=6*1024**3,tasks=128,monitor=guard)
 require(r['execution']=='completed'and r['all_processes_closed'],'Ns_balanced_gate_process_failed')
 t=load(O/'tests.json');require(t['testsRun']==t['expected_tests']==q['expected_tests']and t['errors']==t['failures']==t['skipped']==0,'Ns_balanced_gate_incomplete')
 require(_source_snapshot(A,q['actor_commit'])==before,'Ns_balanced_gate_source_changed')
 for key in ('source_job','runtime','source_manifest','predecessor_owner'):require(file_record(Path(q[key]['path']))==q[key],'Ns_balanced_final_input_changed:'+key)
 write(O/'terminal.json',dict(execution='completed',testsRun=t['testsRun'],skipped=0,tests=file_record(O/'tests.json'),process_result=file_record(O/'process/result.json'),source_unchanged=True,source_commit=q['actor_commit'],new_Native_calls=0,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:
 if lease is not None and(not(O/'process/contained/request.json').exists()or inspect(O/'process/contained')['all_processes_closed']):pool.release(lease['token'],note='Thirty-six actual source tests closed; no Native model executed')
'''
for name,text in [('worker.py',worker),('test_runner.py',runner)]:ast.parse(text,feature_version=(3,10));(D/name).write_text(text,'utf8')
q=dict(kind='timelearner_parallel_orders_metadata_preflight',schema_version=1,base='/home/user/Nmsdk-experiments',job_id=job,unit='timelearner-'+job,actor=v['actor']['path'],actor_commit=v['actor']['commit'],source_root_commit=v['actor']['commit'],source_job=v['source_job'],source_manifest=old['source_manifest'],runtime=old['runtime'],sdk_source=old['sdk_source'],predecessor_owner=v['owner'],maximum_output_bytes=256*1024**2,maximum_wait_seconds=18000,expected_tests=36,
 worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),test_runner_sha256=hashlib.sha256((D/'test_runner.py').read_bytes()).hexdigest())
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('4',q['base'],job,D,memory=2*1024**3,wall=3600)
(T/'tl-Worker4-Ns-balanced-gate36-dispatch-20261202.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=launch,expected_tests=36,new_Native_calls=0)))
