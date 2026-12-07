from pathlib import Path
import json,sys,os,time,subprocess,hashlib,shutil,traceback,resource
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A=Path(q['base']),Path(q['actor']);P=B/'readbacks'/(q['job_id']+'-prepare');fixture=Path(q['shared_fixture']);wait=B/'readbacks'/q['wait_for'];sys.path.insert(0,q['bootstrap_actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests

def require(v,why):
 if not v:raise RuntimeError(why)
def write(p,v):
 with p.open('x')as f:json.dump(v,f,indent=2);f.write(chr(10))
require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and file_record(C/'balanced-worker.py')['sha256']==q['balanced_worker_sha256'] and file_record(C/'test-gate.py')['sha256']==q['test_gate_sha256'],'control_bytes_changed')
require(file_record(C/'test-one.py')['sha256']==q['test_one_sha256'],'isolated_test_worker_changed')
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');begun=time.monotonic()
while not(wait/'terminal.json').is_file():
 require(not(wait/'failure.json').exists(),'Publication recovery failed; preserve it; no Native retry')
 require(time.monotonic()-begun<q['wait_seconds'] and not(C/'cancel.request').exists(),'publication_wait_budget');time.sleep(10)
require(json.loads((wait/'terminal.json').read_bytes())['execution']=='completed','successful_88_primary_publication_required')
while pool.inspect()['reserved']['slots']:
 require(time.monotonic()-begun<q['wait_seconds']+180,'previous_worker_lease_not_released');time.sleep(2)
owner=json.loads((wait/'owner.json').read_bytes());stat=Path('/proc',str(owner['pid']),'stat');require(not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']),'archive_controller_still_live')
old=B/'readbacks'/(q['closed_fixture_attempt']+'-prepare');failure=json.loads((old/'failure.json').read_bytes());require(failure['no_Native_started']is True,'unstarted_old_fixture_phase_required');require(not P.exists() and A.is_dir() and fixture.is_dir(),'existing_verified_fixture_and_actor_required');require(shutil.disk_usage(B).free>=q['minimum_local_free_bytes']+q['maximum_local_outputs'],'bounded_test_output_admission')
lease=pool.reserve(q['job_id']+'-prepare',coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'read'),(P,'write'),(Path(q['source']),'read'),(Path(q['runtime']).parent,'read'),(old,'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=q['prepare_memory_bytes'],disk_bytes=q['maximum_local_outputs']));vlease=None;P.mkdir()
try:
 vlease=volume.reserve(q['job_id']+'-read-closed-fixture',[dict(path=str(fixture),access='read'),dict(path=q['source'],access='read')],ttl_seconds=1200,demands=dict(disk_bytes=1));before=_source_snapshot(A,q['actor_commit']);original=Path(q['source'])/'native/job.json';runtime=Path(q['runtime']);src=file_record(original);rt=file_record(runtime);copied=file_record(fixture/'job.json');copied_rt=file_record(fixture/'runtime.json');require(src['size']==q['source_fixture_bytes'] and src['sha256']==q['source_fixture_sha256'] and rt['sha256']==q['runtime_sha256'],'immutable_actual_source_or_runtime_changed');require(all(copied[k]==src[k] for k in ['size','sha256']) and all(copied_rt[k]==rt[k]for k in ['size','sha256']),'closed_fixture_bytes_differ')
 with(P/'tests.stdout.txt').open('x')as stdout,(P/'tests.stderr.txt').open('x')as stderr:
  process=subprocess.Popen([sys.executable,'-B',str(C/'test-gate.py'),str(A),str(fixture),str(P)],stdout=stdout,stderr=stderr,start_new_session=True);started=time.monotonic()
  try:
   while process.poll()is None:
    require(time.monotonic()-started<q['test_wall_seconds'] and not(C/'cancel.request').exists(),'actual_source_declaration_test_wall_or_cancel');require(shutil.disk_usage(B).free>=q['minimum_local_free_bytes'] and sum(p.stat().st_size for p in P.rglob('*')if p.is_file())<=q['maximum_local_outputs'],'test_disk_floor_or_output_bound');pool.heartbeat(lease['token'],ttl_seconds=1200);volume.heartbeat(vlease['token'],ttl_seconds=1200);time.sleep(2)
  except BaseException:
   if process.poll()is None:os.killpg(process.pid,15);process.wait(timeout=20)
   raise
 write(P/'test-process-result.json',dict(returncode=process.returncode,wall_seconds=time.monotonic()-started,stdout_bytes=(P/'tests.stdout.txt').stat().st_size,stderr_bytes=(P/'tests.stderr.txt').stat().st_size));require(process.returncode==0,'actual_source_test_process_failed_see_durable_exit_and_per_test_result');v=json.loads((P/'tests.stdout.txt').read_bytes());write(P/'tests.json',v);require(v['testsRun']==15 and v['skipped']==v['errors']==v['failures']==0,'production_declaration_test_gate_failed')
 require(file_record(original)==src and file_record(runtime)==rt and file_record(fixture/'job.json')==copied and file_record(fixture/'runtime.json')==copied_rt and _source_snapshot(A,q['actor_commit'])==before,'read_only_source_or_actor_changed');require(shutil.disk_usage(B).free>=q['minimum_local_free_bytes'] and sum(p.stat().st_size for p in P.rglob('*')if p.is_file())<=q['maximum_local_outputs'],'test_output_bound');write(P/'terminal.json',dict(execution='completed',testsRun=15,skipped=0,errors=0,failures=0,actual_native_fixture=src,closed_fixture=copied,runtime=rt,actor_commit=q['actor_commit'],no_Native_calls=True,fixture_copied_again=False,maximum_child_peak_rss_bytes=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss*1024))
except BaseException as e:
 write(P/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_Native_started=True,original_sources_retained=True));raise
finally:
 if vlease:volume.release(vlease['token'],note='Existing closed fixture read only; no new Data2 copy.')
 pool.release(lease['token'],note='All actual-source declaration tests ended; scientific phase has separate quantities.')
os.execv(sys.executable,[sys.executable,'-B',str(C/'balanced-worker.py')])
