from pathlib import Path
import ast,hashlib,json,os,subprocess,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);S=Path(q['actor']);audit=Path(q['audit_directory']);O=B/'readbacks'/(q['job_id']+'-prepare');sys.path.insert(0,q['bootstrap_actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot

def require(v,why):
 if not v:raise RuntimeError(why)

def git(*args,cwd):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cwd),*args],stderr=subprocess.STDOUT,timeout=240)
require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and file_record(C/'recognition-worker.py')['sha256']==q['recognition_worker_sha256'],'declared_control_bytes_changed')
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');begun=time.monotonic()
while not (audit/'terminal.json').is_file():
 require(not (audit/'failure.json').exists(),'Source full primary audit failed; preserve it; no Native retry')
 require(time.monotonic()-begun<q['wait_seconds'] and not(C/'cancel.request').exists(),'source_audit_wait_budget');time.sleep(10)
require(json.loads((audit/'terminal.json').read_bytes())['execution']=='completed','successful_full_audit_required')
ac=Path(q['audit_controls']);require(git('rev-parse','HEAD',cwd=ac).decode().strip()==q['audit_control_commit'],'original_audit_controls_changed')
for name in git('ls-tree','-r','--name-only','HEAD',cwd=ac).decode().splitlines():require((ac/name).read_bytes()==git('show','HEAD:'+name,cwd=ac),'original_audit_control_bytes_changed')
while pool.inspect()['reserved']['slots']:
 require(time.monotonic()-begun<q['wait_seconds']+180 and not(C/'cancel.request').exists(),'source_audit_reservation_not_released');time.sleep(2)
owner=json.loads((audit/'owner.json').read_bytes());stat=Path('/proc',str(owner['pid']),'stat')
for _ in range(20):
 if not stat.exists() or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']):break
 time.sleep(1)
require(not stat.exists() or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']),'source_audit_controller_live')
require(not O.exists(),'new_prepare_output_required')
lease=pool.reserve(q['job_id']+'-prepare',coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(C,'read'),(S,'read' if S.exists() else 'write'),(O,'write'),(audit,'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2));O.mkdir()
try:
 if not S.exists():
  raw=(C/'actor.pack').read_bytes();require(hashlib.sha256(raw).hexdigest()==q['actor_pack_sha256'],'actor_pack_changed');S.mkdir();git('init','-q',cwd=S);git('config','core.autocrlf','false',cwd=S);git('config','core.eol','lf',cwd=S);subprocess.run(['git','-C',str(S),'index-pack','--stdin'],input=raw,check=True,capture_output=True);(S/'.git/shallow').write_text(q['actor_commit']+chr(10));git('update-ref','refs/heads/codex/frozen',q['actor_commit'],cwd=S);git('symbolic-ref','HEAD','refs/heads/codex/frozen',cwd=S);git('sparse-checkout','init','--no-cone',cwd=S);git('sparse-checkout','set','--no-cone','/Scripts/StructTrain/TimeLearner/','/Scripts/__init__.py','/Scripts/StructTrain/__init__.py',cwd=S);git('checkout','-q','codex/frozen',cwd=S)
 _source_snapshot(S,q['actor_commit'])
 with (O/'terminal.json').open('x')as f:json.dump(dict(execution='completed',source_audit_control_commit=q['audit_control_commit'],python_actor_commit=q['actor_commit'],sdk_and_runtime_not_modified=True,no_native_calls=True),f)
except BaseException as e:
 with (O/'failure.json').open('x')as f:json.dump(dict(reason=repr(e),traceback=traceback.format_exc(),no_native_started=True),f)
 raise
finally:pool.release(lease['token'],note='Exact Python actor preparation complete; Native phases reserve their own quantities.')
os.execv(sys.executable,[sys.executable,'-B',str(C/'recognition-worker.py')])
