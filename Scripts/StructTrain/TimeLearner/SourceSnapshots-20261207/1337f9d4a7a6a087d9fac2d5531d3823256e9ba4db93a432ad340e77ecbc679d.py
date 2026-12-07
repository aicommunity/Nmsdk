from pathlib import Path
import base64, hashlib, json, os, shutil, subprocess, sys, traceback

C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];W=B/'validation-sources'/q['job_id'];A=Path(q['actor'])
assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.dont_write_bytecode=True;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import file_record
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None
def write(name,value):return write_json_record(O/name,value,output_root=O)
def guard():
 assert shutil.disk_usage(B).free>=int(1.5*1024**3),'Elder_metadata_disk_floor'
 assert _allocated_output_bytes(O)+_allocated_output_bytes(W)<=16*1024**2,'reader_check_output_bound'
 if lease:pool.heartbeat(lease['token'],ttl_seconds=600)
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256']
 assert file_record(C/'runner.py')['sha256']==q['runner_sha256']
 before=_source_snapshot(A,q['actor_commit']);guard()
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(O,'write'),(W,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=16*1024**2))
 write('reservations.json',lease);write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 for projection in q['projections']:
  repo=W/projection['name'];repo.mkdir();subprocess.run(['git','init','-q',str(repo)],check=True,capture_output=True)
  pack=(C/projection['pack_file']).read_bytes();assert hashlib.sha256(pack).hexdigest()==projection['pack_sha256']
  subprocess.run(['git','-C',str(repo),'index-pack','--stdin'],input=pack,check=True,capture_output=True)
  assert subprocess.check_output(['git','-C',str(repo),'rev-parse',projection['commit']+'^{commit}'],text=True).strip()==projection['commit']
  for row in projection['files']:
   raw=subprocess.check_output(['git','-C',str(repo),'show',projection['commit']+':'+row['source_path']]);assert len(raw)==row['bytes']and hashlib.sha256(raw).hexdigest()==row['sha256']
   dest=W/row['destination'];assert dest.resolve().is_relative_to(W.resolve());dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();dest.write_bytes(raw)
  guard()
 subprocess.run(['/usr/bin/python3','-B',str(C/'runner.py'),str(W/'source'),str(W/'iris'),str(O/'checks')],check=True,capture_output=True,timeout=180)
 guard();proof=json.loads((O/'checks/result.json').read_bytes());assert proof['testsRun']==8 and proof['execution']=='completed'
 assert _source_snapshot(A,q['actor_commit'])==before,'original_actor_changed'
 for projection in q['projections']:
  for row in projection['files']:
   assert file_record(W/row['destination'])['sha256']==row['sha256'],'source_or_retained_data_changed'
 write('terminal.json',dict(execution='completed',validity='eight_CSV_regressions_and_explicit_Iris_CLI_controls',result=file_record(O/'checks/result.json'),source_projection_scope=q['projections'],source_and_actor_unchanged=True,archived_scripts_executed=False,new_Native_calls=0,new_Train=False,whole_migration_attested=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True,new_Train=False));raise
finally:
 if lease:pool.release(lease['token'],note='Final active reader checks ended; no Native or historical script execution')
