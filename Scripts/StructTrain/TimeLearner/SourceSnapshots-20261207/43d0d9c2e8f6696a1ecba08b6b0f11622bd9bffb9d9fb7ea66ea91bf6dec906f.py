"""Run four uncovered real native PostTune transaction cases on the frozen current SDK."""
from pathlib import Path
import gc,hashlib,json,os,shutil,sys,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/timelearner-refactor');O=B/'readbacks'/q['job_id'];D=B/'readbacks'/(q['job_id']+'-controller');A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner import contained_process as cp
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.TimeLearner.owned_native_job import _run_owned

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def guard():
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'specification.json')['sha256']==q['specification_sha256']and file_record(Path(q['native_runtime']['path']))==q['native_runtime']
 assert shutil.disk_usage(B).free>=32*1024**3

def worker():
 guard();own=cp.inspect(D/'process/contained');assert not own['all_processes_closed']and own['binding']['initial_main_pid']==os.getpid()
 before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations-genpsi26-20261130.sqlite3');mem=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024;assert mem>=12*1024**3
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(C,'read'),(A,'read'),(Path(q['sdk_source']),'read'),(Path(load(q['native_runtime']['path'])['executable']['path']).parent,'read'),(O,'write'),(D,'read')]],ttl_seconds=15000,demands=dict(slots=1,memory_bytes=9*1024**3,disk_bytes=2*1024**3));O.mkdir();write(O/'reservation.json',lease);write(O/'source-before.json',before)
 try:
  result=run_native_gate(C/'specification.json',O/'native4');guard();assert result['validity']=='valid'and result['inventory']['expected']==result['inventory']['observed']==4
  assert _source_snapshot(A,q['actor_commit'])==before;write(O/'source-after.json',before);write(O/'terminal.json',dict(execution=result['execution'],validity=result['validity'],assertion_status=result['assertion_status'],expected=4,observed=result['inventory']['observed'],failed_test_ids=result['inventory']['failed_test_ids'],actual_gate_result=file_record(O/'native4/result.json'),scope='Classic/Branch x Ns/Rs; real short M2 completed-source PostTune transactions, all five modes plus negative/cancel/rollback controls. Not the M4 480ms scientific matrix.',new_M4_scientific_Train=False,scientific_verdict=None))
 except BaseException as e:
  write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),no_automatic_model_retry=True));raise
 # The maintained exact-owner supervisor recovers this lease after outer and native closure.

def supervise():
 guard();assert not D.exists()and not O.exists();D.mkdir();runtime=dict(schema_version=2,source_closure=dict(kind='timelearner_posttune_native_gate_controller',tool_commit=q['actor_commit'],request_sha256=file_record(C/'request.json')['sha256']),executable=file_record(Path(sys.executable)),app_ini=file_record(C/'request.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='owned Python native4 supervisor; not the C++ runtime'))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(D/'controller-runtime.json',runtime)
 return _run_owned(runtime,['-B',str(C/'worker.py'),'worker'],A,D,O,[O/'native4/process/contained'],Reservations.open_existing(B/'resource-reservations-genpsi26-20261130.sqlite3'),q['job_id'],dict(memory_bytes=1024**3,tasks=128,maximum_wall_seconds=12000),dict(minimum_free_bytes=32*1024**3,maximum_increment_bytes=2*1024**3),[C,D,O],control_guard=guard)
if __name__=='__main__':
 if sys.argv[1]=='worker':worker()
 else:raise SystemExit(supervise())
