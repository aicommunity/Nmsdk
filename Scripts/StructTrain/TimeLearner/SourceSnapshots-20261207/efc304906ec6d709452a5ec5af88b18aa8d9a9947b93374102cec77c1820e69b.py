from pathlib import Path
import os,sys,json,subprocess,hashlib,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,S=map(Path,[q[k]for k in ['base','actor','source_followup']]);P=B/'readbacks'/(q['job_id']+'-prepare');sys.path.insert(0,q['bootstrap_actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
def load(p):return json.loads(Path(p).read_bytes())
def require(v,why):
 if not v:raise RuntimeError(why)
def write(p,v):
 with p.open('x')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'publication-worker.py')['sha256']==q['publication_worker_sha256'],'publication_control_changed');pool=Reservations.open_existing(B/'resource-reservations.sqlite3');begun=time.monotonic()
while True:
 require(time.monotonic()-begun<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'publication_source_wait_limit');require(not(S/'failure.json').exists(),'new_Test_failed_sources_retained')
 if(S/'terminal.json').is_file():
  require(load(S/'terminal.json')['execution']=='completed','new_Test_not_completed');owner=load(S/'owner.json');stat=Path('/proc',str(owner['pid']),'stat')
  if not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']):break
 time.sleep(10)
while pool.inspect()['reserved']['slots']:
 require(time.monotonic()-begun<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'publication_prepare_slot_wait');time.sleep(5)
require(not P.exists(),'new_publication_prepare_required');lease=pool.reserve(q['job_id']+'-prepare',coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'read'if A.exists()else'write'),(P,'write')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2));P.mkdir()
try:
 if not A.exists():
  raw=(C/'actor.pack').read_bytes();require(hashlib.sha256(raw).hexdigest()==q['actor_pack_sha256'],'publication_actor_pack_changed');A.mkdir()
  def git(*args,input=None):return subprocess.check_output(['git','-C',str(A),*args],input=input,stderr=subprocess.STDOUT,timeout=180)
  git('init','-q');git('config','core.autocrlf','false');git('config','core.eol','lf');git('index-pack','--stdin',input=raw);(A/'.git/shallow').write_text(q['actor_commit']+chr(10));git('update-ref','refs/heads/codex/frozen',q['actor_commit']);git('symbolic-ref','HEAD','refs/heads/codex/frozen');git('sparse-checkout','init','--no-cone');git('sparse-checkout','set','--no-cone','/Scripts/');git('checkout','-q','codex/frozen')
 _source_snapshot(A,q['actor_commit']);write(P/'terminal.json',dict(execution='completed',Python_actor=q['actor_commit'],source_Test=file_record(S/'terminal.json'),new_native_calls=0,SDK_and_source_Test_unchanged=True))
except BaseException as e:write(P/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:pool.release(lease['token'],note='Exact Python report source prepared; publication phase obtains its own real Main1 reservation.')
os.execv(sys.executable,[sys.executable,'-B',str(C/'publication-worker.py')])
