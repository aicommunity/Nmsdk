from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);wait=B/'readbacks'/q['wait_for'];P=B/'readbacks'/(q['job_id']+'-prepare');sys.path.insert(0,q['bootstrap_actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests

def require(v,why):
 if not v:raise RuntimeError(why)
def git(*args,cwd=A):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cwd),*args],stderr=subprocess.STDOUT,timeout=240)
def write(p,v):
 with p.open('x')as f:json.dump(v,f,indent=2);f.write(chr(10))
require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and file_record(C/'balanced-worker.py')['sha256']==q['balanced_worker_sha256'] and file_record(C/'test-gate.py')['sha256']==q['test_gate_sha256'],'control_bytes_changed')
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');begun=time.monotonic()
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
require(not P.exists() and not A.exists() and shutil.disk_usage(B).free>=2*1024**3+64*1024**2,'new_bounded_actor_prepare_required')
lease=pool.reserve(q['job_id']+'-prepare',coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'write'),(P,'write'),(Path(q['source']),'read'),(Path(q['runtime']).parent,'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2));P.mkdir()
try:
 raw=(C/'actor.pack').read_bytes();require(hashlib.sha256(raw).hexdigest()==q['actor_pack_sha256'],'actor_pack_changed');A.mkdir();git('init','-q');git('config','core.autocrlf','false');git('config','core.eol','lf');subprocess.run(['git','-C',str(A),'index-pack','--stdin'],input=raw,check=True,capture_output=True);(A/'.git/shallow').write_text(q['actor_commit']+chr(10));git('update-ref','refs/heads/codex/frozen',q['actor_commit']);git('symbolic-ref','HEAD','refs/heads/codex/frozen');git('sparse-checkout','init','--no-cone');git('sparse-checkout','set','--no-cone','/Scripts/');git('checkout','-q','codex/frozen');before=_source_snapshot(A,q['actor_commit'])
 fixture=P/'fixture';fixture.mkdir();original=Path(q['source'])/'native/job.json';runtime=Path(q['runtime']);src=file_record(original);rt=file_record(runtime);shutil.copyfile(original,fixture/'job.json');shutil.copyfile(runtime,fixture/'runtime.json');require(file_record(fixture/'job.json')['sha256']==src['sha256'] and file_record(fixture/'runtime.json')['sha256']==rt['sha256'],'actual_fixture_bytes_changed')
 p=subprocess.run([sys.executable,'-B',str(C/'test-gate.py'),str(A),str(fixture)],capture_output=True,text=True,timeout=600);(P/'tests.stdout.txt').write_text(p.stdout);(P/'tests.stderr.txt').write_text(p.stderr);v=json.loads(p.stdout);write(P/'tests.json',v);require(p.returncode==0 and v['testsRun']==15 and v['skipped']==v['errors']==v['failures']==0,'production_declaration_test_gate_failed')
 require(file_record(original)==src and file_record(runtime)==rt and _source_snapshot(A,q['actor_commit'])==before,'source_after_gate_changed');require(shutil.disk_usage(B).free>=2*1024**3 and sum(p.stat().st_size for root in [A,P]for p in root.rglob('*')if p.is_file())<=64*1024**2,'actor_prepare_disk_bound')
 write(P/'terminal.json',dict(execution='completed',testsRun=15,skipped=0,errors=0,failures=0,actual_native_fixture=src,runtime=rt,actor_commit=q['actor_commit'],no_Native_calls=True))
except BaseException as e:
 write(P/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_Native_started=True,original_sources_retained=True));raise
finally:pool.release(lease['token'],note='Actual source fixture and all 15 declaration tests ended; scientific phase reserves its own quantities.')
os.execv(sys.executable,[sys.executable,'-B',str(C/'balanced-worker.py')])
