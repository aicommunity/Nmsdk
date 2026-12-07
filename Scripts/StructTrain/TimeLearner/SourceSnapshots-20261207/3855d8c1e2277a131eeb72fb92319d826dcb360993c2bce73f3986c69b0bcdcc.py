from pathlib import Path
import datetime,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/timelearner-refactor');A=Path('/home/user/Nmsdk-operators/generated-catalogue-capture-20261130');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']
name='Jump12-PostTune-full-modes-native4-20261130';source=B/'readbacks'/name;oldC=B/'requests'/name;controller=B/'readbacks'/(name+'-controller');native=source/'native4'
assert inspect(controller/'process/contained')['all_processes_closed'] and inspect(native/'process/contained')['all_processes_closed']
spec=load(native/'specification.json');inventory=audit_junit(native/'native.xml',spec['expected_test_ids']);assert inventory['assertion_status']=='passed'and inventory['expected']==inventory['observed']==4
assert load(native/'result.json')['inventory']==inventory and load(source/'terminal.json')['assertion_status']=='passed'
oldrequest=load(oldC/'request.json');SDK=Path(oldrequest['sdk_source']);runtime=load(oldrequest['native_runtime']['path']);verify_runtime(runtime);assert source_closure(SDK)==runtime['source_closure']
archive=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');O=data/'experiments/timelearner'/q['job_id']
assert not O.exists()and hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
assert load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3'and shutil.disk_usage(B).free>=32*1024**3
assert shutil.disk_usage(data).free>=18*1024**3
group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
assert group.name==q['unit']+'.service'and(group/'memory.max').read_text().strip()==str(2*1024**3)
aux=Reservations.open_existing(B/'resource-reservations-archive-only-20261130.sqlite3');volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
lease=aux.reserve(q['job_id'],[dict(path=str(p),access='read')for p in [C,A,oldC,source,controller,SDK]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=64*1024**2))
try:disklease=volume.reserve(q['job_id']+'-derived',[dict(path=str(O),access='write')],ttl_seconds=600,demands=dict(disk_bytes=2*1024**3))
except BaseException:
 aux.release(lease['token'],note='Archive output not reserved; no model call or source mutation.');raise
O.mkdir();write(O/'reservations.json',dict(memory=lease,derived_output=disklease));write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
before=_source_snapshot(A,q['actor_commit']);write(O/'source-before.json',before);stop=threading.Event();errors=[];start=time.monotonic()
def guard():
 assert not errors and time.monotonic()-start<10800 and not(C/'cancel.request').exists()
 assert shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=2*1024**3
 aux.heartbeat(lease['token'],ttl_seconds=600);volume.heartbeat(disklease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 files={};aliases={}
 def tree(prefix,root):
  root=Path(root).resolve(strict=True)
  for folder,dirs,names in os.walk(root,followlinks=False):
   dirs[:]=sorted(d for d in dirs if d!='.git')
   assert all(not(Path(folder)/d).is_symlink()for d in dirs)
   for n in sorted(names):
    if n=='.git':continue
    p=Path(folder)/n;key=prefix+'/'+p.relative_to(root).as_posix();assert p.is_file()
    if p.is_symlink():aliases[key]=dict(original_link=os.readlink(p),restoration='regular bytes')
    files[key]=p.resolve(strict=True)
 for prefix,root in [('primary',source),('controls',oldC),('controller',controller),('SDK-source',SDK),('analysis-source',A),('native-runtime',Path(runtime['executable']['path']).parent),('archive-controls',C)]:tree(prefix,root)
 files['runtime-manifest.json']=Path(oldrequest['native_runtime']['path'])
 for role in ['compiler','app_ini']:
  r=runtime[role];p=Path(r['path']);actual=file_record(p);assert all(actual[k]==r[k]for k in ('sha256','size'));files['build-provenance/'+role+'-'+p.name]=p
 for rec in load(native/'process/loaded-files.json'):
  p=Path(rec['path']);assert file_record(p)==rec;files['actual-loaded-files/'+rec['sha256']+'/'+p.name]=p
 for label,path in [('original',oldC),('archive',C)]:
  dest=O/(label+'-controls.bundle');r=subprocess.run(['git','-C',str(path),'bundle','create',str(dest),'HEAD'],capture_output=True,timeout=60);assert r.returncode==0,r.stderr;files['control-Git/'+dest.name]=dest
 write(O/'file-aliases.json',aliases);files['file-aliases.json']=O/'file-aliases.json';expanded=sum(p.stat().st_size for p in files.values());assert expanded<=8*1024**3
 write(O/'input-inventory.json',dict(members=len(files),expanded_bytes=expanded,new_native_model_calls=0));guard()
 packed=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);assert packed['expanded_bytes']==expanded and packed['archive_bytes']<1024**3;guard()
 primary=store(O/'bundle/primary.tar.xz',archive);bundle=store(O/'bundle/bundle.json',archive);resolve(primary,archive);resolve(bundle,archive)
 assert audit_junit(native/'native.xml',spec['expected_test_ids'])==inventory and source_closure(SDK)==runtime['source_closure'] and _source_snapshot(A,q['actor_commit'])==before
 assert inspect(controller/'process/contained')['all_processes_closed']and inspect(native/'process/contained')['all_processes_closed']
 receipt=dict(kind='timelearner_native_PostTune_full_modes_primary',schema_version=1,source_job=name,bundle=bundle,primary=primary,members=len(files),expanded_bytes=expanded,expected=4,observed=4,assertion_status='passed',full_native_SDK_runtime_and_loaded_files_retained=True,source_unchanged=True,new_native_model_calls=0,independent_restore_pending=True,scientific_M4_matrix=False,fixture_M=2,fixture_duration_seconds=.03,scope='Classic/Branch x Ns/Rs; full five-mode transactions and negative/cancellation/rollback controls',scientific_verdict=None)
 friendly=archive/'experiments/2026-11-30/Jump12-PostTune-full-modes-native4-primary-20261130.json';write(friendly,receipt);assert load(friendly)==receipt;write(O/'source-after.json',before)
 write(O/'terminal.json',dict(execution='completed',receipt=receipt,friendly=file_record(friendly),new_native_model_calls=0,derived_output_handoff_pending=True,derived_output_token=disklease['token'],minimum_Root_free_bytes=32*1024**3,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_retained=True,new_native_model_calls=0,no_automatic_native_retry=True));raise
finally:
 stop.set();thread.join(15);aux.release(lease['token'],note='Closed archive-only reader; source/runtime unchanged, Data2 derived output retained until explicit handoff.')
