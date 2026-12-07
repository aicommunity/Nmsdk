from pathlib import Path
import datetime,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B=Path('/home/user/timelearner-refactor');A=Path('/home/user/Nmsdk-operators/generated-catalogue-capture-20261130')
sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')

assert file_record(C/'worker.py')['sha256']==q['worker_sha256']
source_job='GenPsi-Jump12-ClassicGen-20261130-r3';old=B/'readbacks'/source_job;oldC=B/'requests'/source_job
original=load(oldC/'request.json');own=load(old/'owner.json');D=Path(original['data_root'])/'experiments/timelearner'/source_job
O=Path(original['data_root'])/'experiments/timelearner'/q['job_id'];archive=Path(original['archive_root']);SDK=Path(original['sdk_source'])
assert not O.exists()and shutil.disk_usage(B).free>=32*1024**3+64*1024**2
assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
assert load(Path(original['data_root'])/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3'
assert inspect(Path(own['controller_directory']))['all_processes_closed']
native=[p.parent for p in D.glob('**/contained/request.json')];assert len(native)==1 and all(inspect(p)['all_processes_closed']for p in native)
assert load(D/'Classic-Rs-Gen-2000Hz-train/native/execution.json')['training_outcome']=='invalid_observation'
available=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024
assert available>=8*1024**3 and shutil.disk_usage(D).free>=16*1024**3+2*1024**3
group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
assert group.name==q['unit']+'.service'and(group/'memory.max').read_text().strip()==str(2*1024**3)
# This archive-only pool holds2GiB and one low-priority CPU share. Old source
# writers remain fenced by their original leases until the verified handoff.
aux=Reservations(B/'resource-reservations-archive-only-20261130.sqlite3',capacity=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=64*1024**2))
volume=Reservations.open_existing(Path(original['volume_registry']))
for registry,needed in [(aux,dict(slots=1,memory_bytes=2*1024**3,disk_bytes=64*1024**2)),(volume,dict(disk_bytes=2*1024**3))]:
 held=[x for x in registry.inspect()['leases']if x['state']=='held']
 assert all(sum(x.get('demands',{}).get(k,0)for x in held)+needed.get(k,0)<=v for k,v in registry.capacity.items())
lease=aux.reserve(q['job_id'],[dict(path=str(p),access='read')for p in [C,A,oldC,old,D,SDK,O]],ttl_seconds=600,
 demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=64*1024**2))
data_lease=volume.reserve(q['job_id']+'-derived',[dict(path=str(O),access='write')],ttl_seconds=600,demands=dict(disk_bytes=2*1024**3))
O.mkdir();write(O/'reservations.json',dict(memory=lease,derived_output=data_lease,derived_output_retained_until_explicit_handoff=True))
write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
 boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit'],control_group=str(group)))
before=_source_snapshot(A,q['actor_commit']);write(O/'source-before.json',before)
stop=threading.Event();errors=[];begun=time.monotonic()
def guard():
 assert not errors and time.monotonic()-begun<14400 and not(C/'cancel.request').exists()
 assert shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=2*1024**3
 aux.heartbeat(lease['token'],ttl_seconds=600);volume.heartbeat(data_lease['token'],ttl_seconds=600)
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
   for d in dirs:assert not(Path(folder)/d).is_symlink(),'unexpected_directory_alias'
   for name in sorted(names):
    if name=='.git':continue
    p=Path(folder)/name;relative=prefix+'/'+p.relative_to(root).as_posix();assert p.is_file()
    if p.is_symlink():aliases[relative]=dict(original_link=os.readlink(p),restoration='regular bytes; original link not recreated')
    files[relative]=p.resolve(strict=True)
 tree('primary',D);tree('metadata',old);tree('controls',oldC);tree('controller',Path(own['controller_directory']).parent)
 tree('previous-archive-failure',Path(original['data_root'])/'experiments/timelearner/Jump12-ClassicGen-complete-primary-archive-20261130')
 tree('previous-archive-failure-controls',B/'requests/Jump12-ClassicGen-complete-primary-archive-20261130')
 runtime=load(original['runtime_manifest']['path']);verify_runtime(runtime);assert source_closure(SDK)==runtime['source_closure']
 tree('SDK-source',SDK);tree('archive-source',A);tree('native-runtime',Path(runtime['executable']['path']).parent)
 if Path(original['python_source'])!=SDK:tree('original-analysis-source',Path(original['python_source']))
 files['runtime-manifest.json']=Path(original['runtime_manifest']['path'])
 for role in ['compiler','app_ini']:
  r=runtime[role];actual=file_record(Path(r['path']));assert all(actual[k]==r[k]for k in ('sha256','size'))
  files['build-provenance/'+role+'-'+Path(r['path']).name]=Path(r['path'])
 for rec in load(native[0].parent/'loaded-files.json'):
  assert file_record(Path(rec['path']))==rec;files['actual-loaded-files/'+rec['sha256']+'/'+Path(rec['path']).name]=Path(rec['path'])
 assert set(original['gate_inputs'])=={'specification.json','runtime.json','native.xml','result.json'},'original_gate_input_schema_changed'
 records=list(original['source_jobs'].values())+list(original['gate_inputs'].values())+[original['shared_admission'],original['patterns']]+original['prior_batches']
 for i,r in enumerate(records):
  assert file_record(Path(r['path']))==r;files['bound-inputs/'+str(i)+'/'+Path(r['path']).name]=Path(r['path'])
 for name,path in [('source',oldC),('archive',C)]:
  dest=O/(name+'-controls.bundle');z=subprocess.run(['git','-C',str(path),'bundle','create',str(dest),'HEAD'],capture_output=True,timeout=60)
  assert z.returncode==0,z.stderr.decode(errors='replace');files['control-Git/'+dest.name]=dest
 tree('archive-declaration',C);write(O/'file-aliases.json',aliases);files['file-aliases.json']=O/'file-aliases.json'
 expanded=sum(p.stat().st_size for p in files.values());assert expanded<=8*1024**3
 write(O/'input-inventory.json',dict(members=len(files),expanded_bytes=expanded,new_native_model_calls=0));guard()
 packed=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True)
 assert packed['expanded_bytes']==expanded and packed['archive_bytes']<1024**3;guard()
 primary=store(O/'bundle/primary.tar.xz',archive);bundle=store(O/'bundle/bundle.json',archive)
 resolve(primary,archive);resolve(bundle,archive)
 assert inspect(Path(own['controller_directory']))['all_processes_closed']and all(inspect(p)['all_processes_closed']for p in native)
 assert source_closure(SDK)==runtime['source_closure']and _source_snapshot(A,q['actor_commit'])==before;guard()
 receipt=dict(kind='timelearner_closed_Classic_Gen_complete_Train_primary',schema_version=1,bundle=bundle,primary=primary,
  members=len(files),expanded_bytes=expanded,original_Train_outcome='invalid_observation',native_calls_repeated=0,
  full_native_SDK_runtime_and_loaded_files_retained=True,file_aliases_retained_as_regular_bytes=True,
  source_unchanged=True,independent_restore_pending=True,software_gate_primary_corpus_complete=False,scientific_verdict=None)
 friendly=archive/'experiments/2026-11-30/Jump12-ClassicRs-Gen-complete-Train-primary-20261130.json';write(friendly,receipt)
 assert load(friendly)==receipt;write(O/'receipt.json',receipt)
 # Recover original source reservations only after full canonical primary,
 # source controls, SDK, runtime and actual loaded bytes have been verified.
 registry=Reservations.open_existing(Path(original['resource_registry']))
 note='Verified complete canonical compressed Train/runtime primary '+bundle['sha256']+'; original publication error and invalid Train retained; no source files removed.'
 events={}
 for name,record in [('native',load(old/'Classic-Rs-Gen-2000Hz-train-reservation.json')['pool']),('controller',load(old/'whole-controller-reservation.json')['lease'])]:
  rows=[v for v in registry.inspect()['leases']if v['token']==record['token']];assert len(rows)==1
  if rows[0]['state']=='held':events[name]=registry.recover_closed_worker(record['token'],Path(own['controller_directory']),note=note)
  else:assert rows[0]['state']=='released';events[name]=dict(already_released=True,token=record['token'])
 original_data=load(old/'whole-volume-reservation.json');rows=[v for v in volume.inspect()['leases']if v['token']==original_data['token']];assert len(rows)==1
 if rows[0]['state']=='held':events['source_data']=volume.recover_closed_worker(original_data['token'],Path(own['controller_directory']),note=note)
 else:assert rows[0]['state']=='released';events['source_data']=dict(already_released=True,token=original_data['token'])
 write(O/'original-reservation-recovery.json',events);event_ref=store(O/'original-reservation-recovery.json',archive);resolve(event_ref,archive)
 write(O/'source-after.json',before);write(O/'terminal.json',dict(execution='completed',receipt=receipt,friendly=file_record(friendly),
  original_reservation_recovery=event_ref,original_data_bytes_recovered=4*1024**3,original_main_pool_resources_recovered=True,
  original_Root_handoff_previously_repaired=True,derived_output_token=data_lease['token'],derived_output_handoff_pending=True,
  source_unchanged=True,new_native_model_calls=0,minimum_Root_free_bytes=32*1024**3,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),original_sources_retained=True,new_native_model_calls=0,no_model_retry=True));raise
finally:
 stop.set();thread.join(15);aux.release(lease['token'],note='Archive-only reader closed; no native model processes. Derived Data2 output remains held until its explicit handoff.')
