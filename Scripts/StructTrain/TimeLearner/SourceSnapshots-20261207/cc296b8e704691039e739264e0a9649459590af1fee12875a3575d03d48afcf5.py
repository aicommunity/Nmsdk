from pathlib import Path
import os,sys,json,time,subprocess,hashlib,ast,threading,traceback,unittest,io
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=B/'operators'/q['actor_directory'];sys.path.insert(0,q['existing_actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
def need(v,why):
 if not v:raise RuntimeError(why)
def write(p,v):return write_json_record(p,v,output_root=O)['file']
need(hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']and not A.exists()and not O.exists(),'fresh_actor_required');pool=Reservations.open_existing(B/'resource-reservations.sqlite3');begin=time.monotonic()
while pool.inspect()['reserved']['slots']:
 need(time.monotonic()-begin<3600,'actor_preparation_real_slot_wait');time.sleep(5)
lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'write'),(O,'write'),(Path(q['source_native_job']).parent,'read'),(Path(q['runtime']).parent,'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=128*1024**2));stop=threading.Event();errors=[]
try:
 O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 def watch():
  while not stop.wait(10):
   try:
    need(_allocated_output_bytes(O)+(_allocated_output_bytes(A)if A.exists()else 0)<=128*1024**2,'actor_output_budget');pool.heartbeat(lease['token'],ttl_seconds=1200)
   except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();projection=json.loads((C/'projection.json').read_bytes());raw=(C/'source.pack').read_bytes();need(len(raw)==projection['pack']['bytes']and hashlib.sha256(raw).hexdigest()==projection['pack']['sha256']and projection['commit']==q['actor_commit'],'actor_pack_binding');A.mkdir()
 env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}
 def git(*args,**kw):return subprocess.check_output(['git','-C',str(A),*args],env=env,stderr=subprocess.STDOUT,**kw)
 git('init','-q');git('config','core.autocrlf','false');git('config','core.eol','lf');git('index-pack','--stdin',input=raw);(A/'.git/shallow').write_text(q['actor_commit']+'\n');git('config','core.sparseCheckout','true');(A/'.git/info/sparse-checkout').write_text(''.join('/'+n+'\n'for n in projection['prefixes']));git('checkout','-qb','codex/portable-python-source',q['actor_commit']);parsed=0
 for name in projection['prefixes']:
  p=A/name;body=p.read_bytes();row=projection['inventory'][name];need(len(body)==row['bytes']and hashlib.sha256(body).hexdigest()==row['sha256'],'actor_materialized_bytes:'+name)
  if name.endswith('.py'):ast.parse(body,feature_version=(3,10));parsed+=1
 # Remove all existing actor imports, so tests use only the exact new Git tree.
 for name in list(sys.modules):
  if name=='Scripts'or name.startswith('Scripts.'):del sys.modules[name]
 sys.path=[str(A)]+[p for p in sys.path if p!=q['existing_actor']]
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 before=_source_snapshot(A,q['actor_commit']);os.environ['TIMELEARNER_CADENCE_JOB']=q['source_native_job'];os.environ['TIMELEARNER_CADENCE_RUNTIME']=q['runtime'];suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_frozen_cadence_campaign');log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite);write(O/'tests.json',dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),log=log.getvalue(),actual_fixture=q['source_native_job'],runtime=q['runtime'],native_calls=0));need(result.wasSuccessful()and result.testsRun==3 and not result.skipped,'portable_campaign_gate_failed');need(_source_snapshot(A,q['actor_commit'])==before and not errors,'actor_changed_during_test');write(O/'terminal.json',dict(execution='completed',actor=str(A),actor_commit=q['actor_commit'],selected_python_AST_verified=parsed,testsRun=result.testsRun,skipped=len(result.skipped),source_bytes_verified=True,new_Native_calls=0))
except BaseException as e:
 if O.exists():write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0))
 raise
finally:
 stop.set()
 if 'thread'in globals():thread.join(15)
 pool.release(lease['token'],note='Portable Python actor preparation/test ended; no Native launched.')
