from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);wait=B/'readbacks'/q['wait_for'];P=B/'readbacks'/(q['job_id']+'-prepare');fixture=Path(q['shared_fixture']);V=Path(q['data']);sys.path.insert(0,q['bootstrap_actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests

def require(v,why):
 if not v:raise RuntimeError(why)
def git(*args,cwd=A):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cwd),*args],stderr=subprocess.STDOUT,timeout=240)
def write(p,v):
 with p.open('x')as f:json.dump(v,f,indent=2);f.write(chr(10))
require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and file_record(C/'balanced-worker.py')['sha256']==q['balanced_worker_sha256'] and file_record(C/'test-gate.py')['sha256']==q['test_gate_sha256'],'control_bytes_changed')
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');begun=time.monotonic()
while not (wait/'terminal.json').is_file():
 require(not(wait/'failure.json').exists(),'Source primary audit failed; keep all data; no Native retry')
 require(time.monotonic()-begun<q['wait_seconds'] and not(C/'cancel.request').exists(),'primary_audit_wait_budget');time.sleep(10)
require(json.loads((wait/'terminal.json').read_bytes())['execution']=='completed','successful_88_primary_audit_required')
while pool.inspect()['reserved']['slots']:
 require(time.monotonic()-begun<q['wait_seconds']+180,'previous_worker_lease_not_released');time.sleep(2)
owner=json.loads((wait/'owner.json').read_bytes());stat=Path('/proc',str(owner['pid']),'stat')
for _ in range(20):
 if not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']):break
 time.sleep(1)
require(not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']),'archive_controller_still_live')
require(json.loads((V/'data.root.json').read_bytes())['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3','shared_data_marker_changed')
require(not P.exists() and not A.exists() and not fixture.exists(),'new_bounded_actor_prepare_required')
require(shutil.disk_usage(B).free>=q['minimum_local_free_bytes']+q['maximum_local_outputs'] and shutil.disk_usage(V).free>=32*1024**3+q['maximum_fixture_outputs'],'separate_prepare_disk_admission')
original=Path(q['source'])/'native/job.json';runtime=Path(q['runtime']);src=file_record(original);rt=file_record(runtime)
require(src['size']==q['source_fixture_bytes'] and src['sha256']==q['source_fixture_sha256'] and rt['sha256']==q['runtime_sha256'],'actual_fixture_and_runtime_changed')
lease=pool.reserve(q['job_id']+'-prepare',coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'write'),(P,'write'),(Path(q['source']),'read'),(runtime.parent,'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=q['prepare_memory_bytes'],disk_bytes=q['maximum_local_outputs']));vol=None;P.mkdir()
try:
 vol=volume.reserve(q['job_id']+'-fixture',[dict(path=str(fixture),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_fixture_outputs']))
 raw=(C/'actor.pack').read_bytes();require(hashlib.sha256(raw).hexdigest()==q['actor_pack_sha256'],'actor_pack_changed');A.mkdir();git('init','-q');git('config','core.autocrlf','false');git('config','core.eol','lf');subprocess.run(['git','-C',str(A),'index-pack','--stdin'],input=raw,check=True,capture_output=True);(A/'.git/shallow').write_text(q['actor_commit']+chr(10));git('update-ref','refs/heads/codex/frozen',q['actor_commit']);git('symbolic-ref','HEAD','refs/heads/codex/frozen');git('sparse-checkout','init','--no-cone');git('sparse-checkout','set','--no-cone','/Scripts/');git('checkout','-q','codex/frozen');before=_source_snapshot(A,q['actor_commit'])
 fixture.mkdir(parents=True);shutil.copyfile(original,fixture/'job.json');shutil.copyfile(runtime,fixture/'runtime.json')
 for _ in range(10):
  copied=file_record(fixture/'job.json');copied_rt=file_record(fixture/'runtime.json')
  if copied['size']==src['size'] and copied['sha256']==src['sha256'] and copied_rt['size']==rt['size'] and copied_rt['sha256']==rt['sha256']:break
  require(copied['sha256']==src['sha256'] and copied_rt['sha256']==rt['sha256'],'fixture_bytes_changed');time.sleep(.5)
 require(copied['size']==src['size'] and copied_rt['size']==rt['size'],'new_fixture_metadata_did_not_settle')
 p=subprocess.run([sys.executable,'-B',str(C/'test-gate.py'),str(A),str(fixture)],capture_output=True,text=True,timeout=600);(P/'tests.stdout.txt').write_text(p.stdout);(P/'tests.stderr.txt').write_text(p.stderr);v=json.loads(p.stdout);write(P/'tests.json',v);require(p.returncode==0 and v['testsRun']==15 and v['skipped']==v['errors']==v['failures']==0,'production_declaration_test_gate_failed')
 require(file_record(original)==src and file_record(runtime)==rt and _source_snapshot(A,q['actor_commit'])==before,'source_after_gate_changed')
 require(shutil.disk_usage(B).free>=q['minimum_local_free_bytes'] and sum(p.stat().st_size for root in [A,P]for p in root.rglob('*')if p.is_file())<=q['maximum_local_outputs'],'actor_prepare_disk_bound')
 require(sum(p.stat().st_size for p in fixture.rglob('*')if p.is_file())<=q['maximum_fixture_outputs'] and shutil.disk_usage(V).free>=32*1024**3,'shared_fixture_disk_bound')
 write(P/'terminal.json',dict(execution='completed',testsRun=15,skipped=0,errors=0,failures=0,actual_native_fixture=src,copied_fixture=copied,runtime=rt,actor_commit=q['actor_commit'],fixture_path=str(fixture),fixture_disk_bytes=q['maximum_fixture_outputs'],local_disk_bytes=q['maximum_local_outputs'],no_Native_calls=True))
except BaseException as e:
 write(P/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_Native_started=True,original_sources_retained=True));raise
finally:
 if vol:volume.release(vol['token'],note='Actual fixture declarations tested; bounded duplicate on Data2 retained for review.')
 pool.release(lease['token'],note='Actual source fixture and all declaration tests ended; scientific phase reserves its own quantities.')
os.execv(sys.executable,[sys.executable,'-B',str(C/'balanced-worker.py')])
