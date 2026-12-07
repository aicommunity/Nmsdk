from tl_remote_api_20261130 import *
j='Jump12-Pulse0d-SDK-and-actual-loaded-runtime-primary-20261130';D=T/(j+'-controls');D.mkdir()
w=r'''from pathlib import Path
import datetime,hashlib,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);S=Path(q['sdk']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve

def load(p):return json.loads(p.read_bytes())
def encoded(v):return(json.dumps(v,indent=2,allow_nan=False)+'\n').encode('utf8')
def write(p,v):
 with p.open('xb')as f:f.write(encoded(v));f.flush();os.fsync(f.fileno())
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()and shutil.disk_usage(B).free>=33*1024**3;rp=Path(q['runtime']);runtime=load(rp);verify_runtime(runtime);assert source_closure(S)==runtime['source_closure'];pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(S,'read'),(rp.parent,'read'),(B/'readbacks/jump12-gen-ns-pair-test-20261130-primary','read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=3*1024**3,disk_bytes=1024**3));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[];begun=time.monotonic()

def guard():assert not errors and time.monotonic()-begun<14000 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=1024**3;pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json','runtime-manifest.json':rp};records={};loaded_records=[]
 def retain(record):
  p=Path(record['path']);r=file_record(p);assert r['size']==record['size']and r['sha256']==record['sha256'];files['actual-runtime-files/'+r['sha256']+'/'+p.name]=p;records[str(p)]=r
 def collect(v):
  if type(v)is dict:
   if {'path','size','sha256'}<=set(v):retain(v)
   else:
    for value in v.values():collect(value)
  elif type(v)is list:
   for value in v:collect(value)
 collect(runtime)
 for prefix,root in [('SDK-source',S),('analysis-source',A)]:
  for p in root.rglob('*'):
   if '.git'in p.relative_to(root).parts:continue
   if p.is_file():assert not p.is_symlink();files[prefix+'/'+p.relative_to(root).as_posix()]=p
 for name in ['stockgen-ns-classic-baseline-jump12-20261130','stockgen-ns-classic-geometry2-jump12-20261130']:
  p=B/'readbacks/jump12-gen-ns-pair-test-20261130-primary'/(name+'-frozen-test')/'process/loaded-files.json';loaded=load(p);files['native-loaded-records/'+name+'.json']=p
  for r in loaded:retain(r)
  loaded_records.append(dict(source_job=name,loaded_file_records=file_record(p),actual_loaded_files=len(loaded)))
 expanded=sum(p.stat().st_size for p in files.values());assert expanded<=4*1024**3;write(O/'runtime-byte-binding.json',dict(runtime_fingerprint=runtime['runtime_fingerprint'],source_closure=runtime['source_closure'],runtime_files=list(records.values()),actual_native_loaded_records=loaded_records,model_training_not_repeated=True));files['runtime-byte-binding.json']=O/'runtime-byte-binding.json';bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';primary=store(O/'bundle/primary.tar.xz',arc);reference=store(O/'bundle/bundle.json',arc);verify_runtime(runtime);assert source_closure(S)==runtime['source_closure']and _source_snapshot(A,q['actor_commit'])==before
 for r in records.values():assert file_record(Path(r['path']))==r
 receipt=dict(kind='timelearner_Jump12_Pulse0d_SDK_and_actual_loaded_runtime_primary',schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=bundle['expanded_bytes'],runtime_fingerprint=runtime['runtime_fingerprint'],source_closure=runtime['source_closure'],SDK_source_bytes_included=True,actual_runtime_and_native_loaded_file_bytes_included=True,actual_native_loaded_records=loaded_records,original_build_and_Native_not_repeated=True,independent_restore_pending=True,new_native_model_calls=0,scientific_verdict=None);p=arc/'experiments/2026-11-30/Jump12-Pulse0d-SDK-and-actual-loaded-runtime-primary-20261130.json';raw=encoded(receipt);write(p,receipt);previous=None;fr=None
 for i in range(6):
  try:
   now=file_record(p);assert now['size']==len(raw)and now['sha256']==hashlib.sha256(raw).hexdigest()
   if now==previous:fr=now;break
   previous=now
  except(OSError,RuntimeError,ValueError):previous=None
  time.sleep(2)
 assert fr is not None;write(O/'terminal.json',dict(execution='completed',receipt=receipt,catalogue=fr,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),no_build_or_Native_retry=True,source_unchanged=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='SDK and actual loaded runtime archive complete or failed; no native model calls.')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');info=json.loads(json.loads((T/'tl-cycle-Jump12-SDK-archive-inventory-20261130.json').read_bytes())['stdout']);q=dict(kind='timelearner_verified_current_SDK_runtime_primary_archive',schema_version=1,job_id=j,unit='timelearner-'+j,actor='/home/user/Nmsdk-experiments/operators/fleet-workspace-466-20261130',actor_commit='466cd421783e11753b544e2fd92c1b24d5e7fc86',sdk=info['sdk'],runtime=info['runtime'],minimum_free_bytes=32*1024**3,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),new_native_model_calls=0);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('12','/home/user/Nmsdk-experiments',j,D,memory=3*1024**3,wall=15000))
