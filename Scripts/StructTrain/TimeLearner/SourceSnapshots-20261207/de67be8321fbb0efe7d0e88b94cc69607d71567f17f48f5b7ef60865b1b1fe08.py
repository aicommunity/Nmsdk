from pathlib import Path
import hashlib,json,os,subprocess,sys,traceback
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/(q['job_id']+'-prepare');repository=Path(q['sdk']);S=Path(q['actor']);sys.dont_write_bytecode=True;sys.path.insert(0,q['bootstrap_actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.runtime import file_record

def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2);f.write(chr(10))
def git(*args,cwd=repository):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cwd),*args],stderr=subprocess.STDOUT,timeout=240)
import time
source=Path(q['source']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');begun=time.monotonic()
while not (source/'terminal.json').is_file():
 assert not(source/'failure.json').exists(),'Source pair failed; do not rerun Native.'
 assert time.monotonic()-begun<q['wait_seconds']and not(C/'cancel.request').exists();time.sleep(10)
assert json.loads((source/'terminal.json').read_bytes())['execution']=='completed'
while pool.inspect()['reserved']['slots']:
 assert time.monotonic()-begun<q['wait_seconds']+120;time.sleep(2)
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'audit-worker.py')['sha256']==q['audit_worker_sha256']and not O.exists()and not S.exists();before=git('rev-parse','HEAD');status=git('status','--porcelain','--ignore-submodules=all');common=Path(git('rev-parse','--git-common-dir').decode().strip());common=common if common.is_absolute()else repository/common;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id']+'-prepare',coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(common,'read'),(S,'write'),(O,'write'),(C,'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2));O.mkdir()
try:
 raw=(C/'actor.pack').read_bytes();assert hashlib.sha256(raw).hexdigest()==q['actor_pack_sha256'];S.mkdir();git('init','-q',cwd=S);git('config','core.autocrlf','false',cwd=S);git('config','core.eol','lf',cwd=S);subprocess.run(['git','-C',str(S),'index-pack','--stdin'],input=raw,check=True,capture_output=True);(S/'.git/shallow').write_text(q['actor_commit']+chr(10));git('update-ref','refs/heads/codex/frozen',q['actor_commit'],cwd=S);git('symbolic-ref','HEAD','refs/heads/codex/frozen',cwd=S);git('sparse-checkout','init','--no-cone',cwd=S);git('sparse-checkout','set','--no-cone','/Scripts/StructTrain/TimeLearner/','/Scripts/__init__.py','/Scripts/StructTrain/__init__.py',cwd=S);git('checkout','-q','codex/frozen',cwd=S);assert git('rev-parse','HEAD')==before and git('status','--porcelain','--ignore-submodules=all')==status and not git('status','--porcelain','--ignore-submodules=all',cwd=S);write(O/'terminal.json',dict(execution='completed',python_actor_commit=q['actor_commit'],new_partial_worktree=str(S),existing_repository_HEAD_and_files_unchanged=True,SDK_and_runtime_not_modified=True))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_native_started=True,command_output=getattr(e,'output',b'').decode('utf8','replace')[-6000:]));raise
finally:pool.release(lease['token'],note='Only a new Python worktree prepared; Native phase reserves its own resources.')
os.execv(sys.executable,[sys.executable,'-B',str(C/'audit-worker.py')])
