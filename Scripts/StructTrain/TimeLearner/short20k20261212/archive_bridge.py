"""Finite Elder archive bridge for closed M40 sources; no scientific decoder."""
import sys,os,time,json,hashlib,threading,traceback,shutil,signal,sqlite3
from pathlib import Path
sys.dont_write_bytecode=True
C=Path(__file__).parent;q=json.loads((C/'request.json').read_bytes());J=q['job_id'];G=1024**3
B=Path('/home/user/dendr-timelearner2');H=Path('/home/user/timelearner-refactor');M=Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Work');S=M/'sdk/short20k-sdk-20261212-a1';P=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data');R=Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Data');O=B/'readbacks'/J
assert C==B/'controls'/J and not O.exists() and hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256'];O.mkdir()
sys.path.insert(0,str(S))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext,replicate
from Scripts.StructTrain.TimeLearner.dendr_closed_publication import publish_closed_tree
primary=ArchiveContext(P,'dendr-timelearner2',q['archive_id'],q['primary_storage_id'],'primary');replica=ArchiveContext(R,'dendr-timelearner2',q['archive_id'],q['replica_storage_id'],'replica');primary.checked();replica.checked()
main=Reservations.open_existing(H/'resource-reservations.sqlite3');volume=Reservations.open_existing(H/'resource-reservations-disk2tb.sqlite3')
proof_namespace=q.get('proof_namespace',J);assert proof_namespace in (J,J.replace('-a3','-a2'))
proofs=P/'runs'/proof_namespace;proofs.mkdir(exist_ok=proof_namespace!=J);assert not any(proofs.iterdir());closures=M/'readbacks'/q['queue_id']/'closures'
def read(p):
 assert p.stat().st_size<2*1024**2;return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def progress(stage,**extra):
 p=O/'progress.pending.json';p.write_bytes((json.dumps(dict(stage=stage,**extra))+'\n').encode());os.replace(p,O/'progress.json')
out=[]
def archive_timeout(signum,frame):raise TimeoutError('original_bounded_archive_handoff_expired')
signal.signal(signal.SIGALRM,archive_timeout)
def reserve_bounded(registry,*args,**kwargs):
 while time.monotonic()<deadline:
  try:return registry.reserve(*args,**kwargs)
  except ReservationError as error:
   if str(error) not in ('reservation_capacity_exhausted','reservation_resource_conflict'):raise
  except sqlite3.OperationalError as error:
   if 'locked' not in str(error):raise
  progress('waiting_for_bounded_archive_reservation',request_id=ident);time.sleep(2)
 raise TimeoutError('original_archive_admission_reserve_expired')
def release(registry,lease):
 limit=time.monotonic()+120
 while True:
  try:registry.release(lease['token'],note='Finite closed source archive bridge; no scientific repeat');return
  except sqlite3.OperationalError as error:
   if 'locked' not in str(error) or time.monotonic()>=limit:raise
   time.sleep(2)
for ident in q['request_ids']:
 lease=disk=thread=None;stop=threading.Event();errors=[];closure={};target=O/ident
 try:
  while not (closures/(ident+'.json')).exists():
   assert time.time()<q['stop_new_operations_unix']+7200;progress('waiting_for_closed_source',request_id=ident);time.sleep(10)
  closure=read(closures/(ident+'.json'));assert closure['request_id']==ident
  if closure.get('skipped'):
   v=dict(request_id=ident,skipped=True,replica_verified=False,Native_calls=0,reason=closure['reason']);write(proofs/(ident+'.json'),v);out.append(v);continue
  assert closure['all_controllers_and_Native_closed'] and all(p['all_Native_closed'] and p['handle']['MainPID']=='0' and all(s[0]=='released' for s in p['Main_states']) for p in closure['proofs'])
  assert closure['source_jobs']==q['source_jobs'][ident]
  seconds=closure['maximum_archive_seconds'];deadline=time.monotonic()+seconds
  # Cross-host clocks need not coincide. A120s guard makes the admission
  # conservative; same-host model phases retain their monotonic clocks.
  case_deadline=closure.get('case_deadline_unix')
  if case_deadline is not None:
   assert time.time()+120<case_deadline,'no_original_case_archive_headroom';deadline=min(deadline,time.monotonic()+case_deadline-time.time()-120)
  roots={job:M/'readbacks'/job for job in closure['source_jobs']};assert all(p.is_dir() for p in roots.values())
  target.mkdir();materialized=B/'archive-restores'/J/ident;materialized.parent.mkdir(parents=True,exist_ok=True);package_copy=materialized.with_name(materialized.name+'-package');published=P/'runs'/(J+'-'+ident)
  resources=[(C,'read'),(S,'read'),(target,'write'),(materialized,'write'),(package_copy,'write')]+[(p,'read') for p in roots.values()]
  signal.setitimer(signal.ITIMER_REAL,max(.1,deadline-time.monotonic()))
  lease=reserve_bounded(main,'dtl2-'+J+'-'+ident,[dict(path=str(p),access=a) for p,a in resources],ttl_seconds=7200,demands=dict(memory_bytes=4*G,disk_bytes=32*G,slots=1))
  disk=reserve_bounded(volume,'dtl2-'+J+'-'+ident,[dict(path=str(p),access='write') for p in (P/'objects',published)],ttl_seconds=7200,demands=dict(disk_bytes=8*G));write(target/'reservations.json',dict(main=lease,primary=disk));write(target/'source-closures.json',closure)
  def beat():
   while not stop.wait(5):
    try:
     assert time.monotonic()<deadline and shutil.disk_usage(B).free>=32*G and shutil.disk_usage(P).free>=64*G
     main.heartbeat(lease['token'],ttl_seconds=7200);volume.heartbeat(disk['token'],ttl_seconds=7200)
    except BaseException as e:errors.append(repr(e));return
  thread=threading.Thread(target=beat,daemon=True);thread.start();progress('publishing_closed_source',request_id=ident);signal.setitimer(signal.ITIMER_REAL,max(.1,deadline-time.monotonic()))
  publication=publish_closed_tree(roots,target/'package',published,materialized,primary,maximum_files=40000,maximum_bytes=closure['maximum_source_bytes'],maximum_archive_bytes=closure['maximum_archive_bytes'])
  assert not errors and shutil.disk_usage(R).free>=160*G+sum(r['bytes'] for r in publication['references'].values())
  for name,reference in publication['references'].items():
   replicate(reference,primary,replica);sidecar=R/'runs'/published.name/(name+'.archive.json');sidecar.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(published/(name+'.archive.json'),sidecar);assert sidecar.read_bytes()==(published/(name+'.archive.json')).read_bytes()
  within_budget=not errors and time.monotonic()<deadline
  v=dict(request_id=ident,source_jobs=closure['source_jobs'],replica_verified=True,archive_within_original_case_budget=within_budget,source_files_deleted=0,source_namespace_unchanged=True,Native_calls=0,scientific_windows_repeated=0,scientific_DATA_decoders=0,publication=publication,recorded_unix=time.time(),case_deadline_unix=case_deadline)
  write(target/'terminal.json',v)
 except BaseException as error:
  v=dict(request_id=ident,source_jobs=q['source_jobs'][ident],replica_verified=False,error=repr(error),traceback=traceback.format_exc(),automatic_retry=False,Native_calls=0);write(O/(ident+'-failure.json'),v)
 finally:
  signal.setitimer(signal.ITIMER_REAL,0)
  stop.set()
  if thread:thread.join(timeout=35)
  closing_errors=[]
  for registry,claim in ((volume,disk),(main,lease)):
   if claim:
    try:release(registry,claim)
    except BaseException as error:closing_errors.append(repr(error))
  if not closure.get('skipped'):
   v['resource_closure_verified']=not closing_errors and not (thread and thread.is_alive())
   if closing_errors:v['resource_closure_errors']=closing_errors;v['replica_verified']=False
   if v.get('archive_within_original_case_budget'):v['archive_within_original_case_budget']=time.monotonic()<deadline and v['resource_closure_verified']
   write(proofs/(ident+'.json'),v);out.append(v)
write(O/'terminal.json',dict(execution='completed',validity='valid' if all(v.get('replica_verified') or v.get('skipped') for v in out) else 'technical_incomplete',requests=out,Native_calls=0,scientific_DATA_decoders=0))
progress('closed_finite_archive_bridge')
