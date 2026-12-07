from pathlib import Path
import hashlib,json,os,subprocess,sys,traceback
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/(q['job_id']+'-prepare');repository=Path('/home/user/Nmsdk');S=Path(q['actor']);sys.dont_write_bytecode=True;sys.path.insert(0,q['bootstrap_actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.runtime import file_record

def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2);f.write(chr(10))
def git(*args,cwd=repository):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(cwd),*args],stderr=subprocess.STDOUT,timeout=240)
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'probe-worker.py')['sha256']==q['probe_worker_sha256']and not O.exists()and not S.exists();before=git('rev-parse','HEAD');status=git('status','--porcelain','--ignore-submodules=all');common=Path(git('rev-parse','--git-common-dir').decode().strip());common=common if common.is_absolute()else repository/common;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id']+'-prepare',coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(common,'write'),(S,'write'),(O,'write'),(C,'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2));O.mkdir()
try:
 git('fetch','--no-tags','--no-recurse-submodules','origin',q['actor_commit']);assert git('rev-parse','FETCH_HEAD').decode().strip()==q['actor_commit'];git('worktree','add','--detach','--no-checkout',str(S),q['actor_commit']);git('sparse-checkout','init','--cone',cwd=S);git('sparse-checkout','set','Scripts/StructTrain/TimeLearner',cwd=S);git('checkout','--detach',q['actor_commit'],cwd=S);assert git('rev-parse','HEAD')==before and git('status','--porcelain','--ignore-submodules=all')==status and not git('status','--porcelain','--ignore-submodules=all',cwd=S);write(O/'terminal.json',dict(execution='completed',python_actor_commit=q['actor_commit'],new_partial_worktree=str(S),existing_repository_HEAD_and_files_unchanged=True,SDK_and_runtime_not_modified=True))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_native_started=True));raise
finally:pool.release(lease['token'],note='Only a new Python worktree prepared; Native phase reserves its own resources.')
os.execv(sys.executable,[sys.executable,'-B',str(C/'probe-worker.py')])
