"""Quantity-covered source deployment and production Python gate; no model calculation."""
from pathlib import Path
import os,sys,json,hashlib,subprocess,threading,time,traceback,_thread
sys.dont_write_bytecode=True
q=json.loads(PAYLOAD['request.json']);b=Path(q['base']);C=Path(q['control']);S=Path(q['source']);O=Path(q['output']);begun=time.monotonic()
assert os.uname().nodename and all(not p.exists()for p in(C,S,O))
cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
assert cg.name=='timelearner-'+q['job_id']+'.service'and(cg/'memory.max').read_text().strip()==str(q['memory_bytes'])and(cg/'memory.swap.max').read_text().strip()=='0'and(cg/'pids.max').read_text().strip()=='64'
assert q['native_model_calls_allowed']==0 and q['memory_bytes']==1024**3 and q['disk_bytes']==512*1024**2
ledger={};exec(compile(PAYLOAD['resource_reservations.py'],'<exact-Git-reservations>','exec'),ledger);Reservations=ledger['Reservations']
pool=Reservations.open_existing(b/'resource-reservations.sqlite3');io=Reservations.open_existing(b/'report-reservations.sqlite3')
assert pool.capacity==dict(memory_bytes=16*1024**3,disk_bytes=24*1024**3,slots=1)and io.capacity is None
assert not any(x['state']=='held'for x in pool.inspect()['leases'])and not any(x['state']=='held'for x in io.inspect()['leases'])
import shutil
assert shutil.disk_usage(b).free>=q['minimum_free_bytes']+q['disk_bytes']
resources=[dict(path=str(p),access='write')for p in(C,S,O)]
lease=pool.reserve(q['job_id'],resources,ttl_seconds=600,demands={k:q[k]for k in('memory_bytes','disk_bytes','slots')});iol=None;stop=threading.Event();errors=[];watcher=None
os.environ.update(PYTHONDONTWRITEBYTECODE='1',GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
def write(p,v):
 with p.open('xb')as f:f.write((json.dumps(v,indent=2,allow_nan=False)+'\n').encode());f.flush();os.fsync(f.fileno())
def allocated():
 used=0
 for root in(C,S,O):
  if not root.exists():continue
  for parent,dirs,files in os.walk(root,followlinks=False):
   for n in dirs+files:
    p=Path(parent)/n;assert not p.is_symlink(),'unexpected_namespace_alias';used+=p.stat().st_blocks*512
 return used

def guard():
 assert not errors,json.dumps(errors)
 assert time.monotonic()-begun<q['maximum_seconds']-60
 assert allocated()<q['disk_bytes']-8*1024**2
 assert shutil.disk_usage(b).free>=q['minimum_free_bytes']
 available=int(next(x.split()[1]for x in Path('/proc/meminfo').read_text().splitlines()if x.startswith('MemAvailable:')))*1024
 assert available>=q['minimum_available_memory_bytes']
 pool.heartbeat(lease['token'],ttl_seconds=600)
 if iol:io.heartbeat(iol['token'],ttl_seconds=600)
try:
 iol=io.reserve(q['job_id'],resources+[dict(path=str(b/'bounded-primary-io'),access='write')],ttl_seconds=600)
 for p in(C,S,O):p.mkdir()
 for n,v in PAYLOAD.items():(C/n).write_bytes(v)
 write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=cg.name,invocation_id=os.environ['INVOCATION_ID'],cgroup=str(cg)))
 write(O/'quantity-reservation.json',lease);write(O/'IO-reservation.json',iol)
 def watch():
  while not stop.wait(5):
   try:guard()
   except BaseException as e:
    errors.append(dict(error=type(e).__name__,reason=str(e),traceback=traceback.format_exc()))
    try:write(O/'first-monitor-failure.json',errors[0])
    finally:_thread.interrupt_main()
    return
 watcher=threading.Thread(target=watch,daemon=True);watcher.start()
 def git(*a,data=None):return subprocess.run(['git','-c','core.preloadIndex=false','-c','index.threads=1','-C',str(S),*a],input=data,capture_output=True,check=True).stdout
 p=json.loads(PAYLOAD['source-projection.json']);raw=PAYLOAD['source.pack'];assert(len(raw),hashlib.sha256(raw).hexdigest())==(p['pack']['bytes'],p['pack']['sha256'])
 git('init','-b','codex/workflow89-worker4-20261129');git('config','core.autocrlf','false');git('config','gc.auto','0');git('config','maintenance.auto','false');git('index-pack','--stdin',data=raw)
 (S/'.git/shallow').write_text(p['commit']+'\n');git('config','extensions.partialClone','origin');git('config','remote.origin.promisor','true');git('config','core.sparseCheckout','true');git('config','core.sparseCheckoutCone','false')
 (S/'.git/info/sparse-checkout').write_text('/Scripts/\n/AGENTS.md\n/.gitattributes\n/.gitignore\n/.gitmodules\n');git('reset','--hard',p['commit'])
 assert not git('status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()
 for n,v in p['inventory'].items():
  if n.startswith('Scripts/')or n=='AGENTS.md':
   raw=(S/n).read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(v['bytes'],v['sha256'])
 for a in [['init','-q'],['config','core.autocrlf','false'],['add','.'],['-c','user.name=TimeLearner Operator','-c','user.email=operator@localhost','commit','-qm','Seal exact workflow guard89 validation and source Git projection']]:subprocess.run(['git','-C',str(C),*a],check=True,capture_output=True)
 sys.path.insert(0,str(S))
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 from Scripts.StructTrain.TimeLearner.validation import run_suite
 before=_source_snapshot(S,q['source_commit']);write(O/'source-before.json',before)
 suite=json.loads(PAYLOAD['suite.json']);assert hashlib.sha256(PAYLOAD['suite.json']).hexdigest()==q['suite_sha256']and len(suite['expected_test_ids'])==q['expected_tests']
 guard();result=run_suite(suite,{},O/'validation');write(O/'validation-result.json',result)
 after=_source_snapshot(S,q['source_commit']);write(O/'source-after.json',after);assert after==before
 guard();passed=result['executed_tests']==89 and result['assertion_status']=='passed'and not result['errors']and not result['failures']and not result['skipped']
 write(O/'terminal.json',dict(execution='completed',assertion_status='passed'if passed else'failed',executed_tests=result['executed_tests'],errors=result['errors'],failures=result['failures'],skipped=result['skipped'],source_unchanged=True,source_commit=q['source_commit'],native_model_calls=0,allocated_private_bytes=allocated(),MemoryPeak=(cg/'memory.peak').read_text().strip(),scientific_verdict=None))
 assert passed,'declared_Python_gate_failed'
except BaseException as e:
 if O.is_dir():write(O/'failure.json',dict(error=type(e).__name__,reason=str(e),traceback=traceback.format_exc(),errors=errors,no_model_retry=True))
 raise
finally:
 stop.set()
 if watcher:watcher.join(15)
 # Production suite has returned; no native model process is ever launched by this declared selection.
 if iol:io.release(iol['token'],note='Owned source deployment and declared Python gate closed; original results preserved.')
 pool.release(lease['token'],note='Exact89 metadata/failure gate finished or failed; no native model, no capacity change; all declared files retained.')
