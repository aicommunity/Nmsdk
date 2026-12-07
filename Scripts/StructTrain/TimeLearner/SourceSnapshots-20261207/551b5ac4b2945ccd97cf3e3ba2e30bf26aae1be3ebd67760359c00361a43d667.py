from pathlib import Path
import sys,os,json,time,traceback,shutil
request=Path(sys.argv[1]).resolve(strict=True);C=request.parent;q=json.loads(request.read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor'])
sys.path.insert(0,q['bootstrap_actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
assert C==B/'requests'/q['job_id'] and not O.exists() and not A.exists()
O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],unit=q['unit']))
log=(O/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None
try:
 assert shutil.disk_usage(B).free>=32*1024**3+q['maximum_output_bytes']
 lease=pool.reserve(q['job_id'],[dict(path=str(O),access='write'),dict(path=str(A),access='write'),dict(path=str(C),access='read')],demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=q['maximum_output_bytes']),ttl_seconds=1200)
 write(O/'reservation.json',lease)
 restored=restore_repository(A,load(C/'projection.json'),C);assert restored['commit']==q['actor_commit'];write(O/'source.json',restored)
 before=_source_snapshot(A,q['actor_commit'])
 py=dict(schema_version=2,source_closure=dict(kind='timelearner_parallel_output_validation',actor=q['actor_commit']),executable=file_record(Path(sys.executable)),app_ini=file_record(request),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={k:os.environ[k]for k in ['LD_LIBRARY_PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']if k in os.environ},build_flags=dict(role='Python acceptance; no neural model executed'))
 py['runtime_identity']=runtime_content_identity(py);py['runtime_fingerprint']=digest_json(py['runtime_identity'])
 def guard(_):
  assert shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)+_allocated_output_bytes(A)<=q['maximum_output_bytes']
  pool.heartbeat(lease['token'],ttl_seconds=1200)
 r=execute(py,['-B',str(C/'test_runner.py'),str(A),str(O)],A,O/'process',300,memory_bytes=1024**3,tasks=128,monitor=guard)
 assert r['execution']=='completed' and r['all_processes_closed'],r
 t=load(O/'tests.json');assert t['testsRun']==22 and t['expected_tests']==22 and t['skipped']==t['failures']==t['errors']==0
 assert _source_snapshot(A,q['actor_commit'])==before
 proof=inspect(O/'process/contained');assert proof['all_processes_closed']
 write(O/'terminal.json',dict(execution='completed',tests=t,tests_file=file_record(O/'tests.json'),process_result=file_record(O/'process/result.json'),contained_state=proof,source_unchanged=True,source_commit=q['actor_commit'],new_Native_calls=0,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));raise
finally:
 if lease is not None and (not(O/'process/contained/request.json').exists() or inspect(O/'process/contained')['all_processes_closed']):pool.release(lease['token'],note='Finite metadata acceptance ended; no Native model executed')
