"""Bounded metadata parent. Two closed reviewed workflows share ownership only; their child calls production cores.

Executed initially from a source-bound inline loader. PAYLOAD is decoded in
memory; a real continuous32MiB Root claim precedes all private disk writes.
"""
from pathlib import Path
import base64,datetime,hashlib,json,os,shutil,signal,sqlite3,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
G=1024**3
M=1024**2
def load(p):return json.loads(Path(p).read_bytes())
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def write(p,v):
 with Path(p).open('xb')as f:f.write((json.dumps(v,indent=2,allow_nan=False)+'\n').encode());f.flush();os.fsync(f.fileno())
def main(payload):
 policy=json.loads(base64.b64decode(payload['bootstrap-policy.json']));science=json.loads(base64.b64decode(payload['request.json']));q=policy['administration']
 assert policy['authorization']=='approved_for_one_bounded_attempt'and policy['workflow']in('stock_psi_admission','closed_DATA_recognition')
 assert hashlib.sha256(base64.b64decode(payload['request.json'])).hexdigest()==policy['science_request_sha256']
 base=Path(q['execution_root']);C=base/'requests'/q['job_id'];P=base/'readbacks'/(q['job_id']+'-parent');K=base/'readbacks'/(q['job_id']+'-controller')
 assert base==Path('/media/user/Data/TimeLearnerRefactor')and os.uname().nodename=='M40'
 assert q['limits']['controller_memory_bytes']==G and q['limits']['controller_tasks']==128 and q['limits']['native_memory_bytes']==8*G
 assert 128*M<=q['limits']['maximum_root_new_bytes']<=4*G-32*M and q['limits']['maximum_archive_new_bytes']+policy['parent_archive_max_bytes']==6*G and policy['parent_archive_max_bytes']==256*M
 assert q['resource_registry']==str(base/'resource-reservations-native34-aux-20261129.sqlite3')
 assert q['controller_directory']==str(K/'contained')and not any(p.exists()for p in(C,P,K))
 assert base.resolve(strict=True)==base and subprocess.check_output(['findmnt','-T',str(base),'-no','FSTYPE'],text=True).strip()=='ext4'
 group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
 assert group.name==policy['parent_unit']+'.service' and(group/'memory.max').read_text().strip()==str(G)
 assert(group/'memory.swap.max').read_text().strip()=='0'and(group/'pids.max').read_text().strip()=='128'
 os.environ.update(PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1')
 sys.path.insert(0,q['python_source'])
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
 from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json,source_closure
 from Scripts.StructTrain.TimeLearner import contained_process
 from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
 science_roots=[Path(v)for v in policy['science_Root_scopes']]
 if policy['workflow']=='stock_psi_admission':
  from Scripts.StructTrain.TimeLearner.stock_gen_psi_coordinator import validate_request,root_output_roots
  validate_request(science);assert science['operation']=='admission'and all(science[k]==q[k]for k in q)
  assert science_roots==root_output_roots(science)and q['limits']['maximum_root_new_bytes']==128*M
 assert len(science_roots)<=61 and len(set(science_roots))==len(science_roots)and all(not p.exists()for p in science_roots)
 assert not any(a==b or a.is_relative_to(b)or b.is_relative_to(a)for a in(C,P,K)for b in science_roots)
 assert all(p.is_absolute()and(p.is_relative_to(base/'requests')or p.is_relative_to(base/'readbacks'))and not any(p.is_relative_to(code)or code.is_relative_to(p)for code in(Path(q['python_source']),Path(q['sdk_source'])))for p in science_roots)
 for name,b64 in payload.items():
  assert name==str(Path(name))and not Path(name).is_absolute()and '..'not in Path(name).parts
  raw=base64.b64decode(b64);expected=policy['payload_records'].get(name)
  if expected is not None:assert len(raw)==expected['size']and hashlib.sha256(raw).hexdigest()==expected['sha256']
 assert base64.b64decode(payload['.gitattributes'])==b'* -text\n'
 exec(compile(base64.b64decode(payload['independent-prelaunch.py']), '<independent-DATA-closure-and-retention-check>', 'exec'), {'__name__':'__main__'})
 actor_before=_source_snapshot(Path(q['python_source']),q['actor_commit'])
 proof=load(policy['validation45']['terminal']['path']);assert file_record(Path(policy['validation45']['terminal']['path']))==policy['validation45']['terminal']
 assert proof['executed_tests']==policy['validation45']['expected_tests'] and proof['assertion_status']=='passed' and not proof['failures']and not proof['errors']and not proof['skipped']
 assert file_record(Path(policy['validation45']['source_before']['path']))==policy['validation45']['source_before']
 assert file_record(Path(policy['validation45']['source_after']['path']))==policy['validation45']['source_after']
 assert load(policy['validation45']['source_before']['path'])==load(policy['validation45']['source_after']['path'])==actor_before
 sdkproof=load(policy['SDK_source_seal']['path']);assert file_record(Path(policy['SDK_source_seal']['path']))==policy['SDK_source_seal']
 assert source_closure(Path(q['sdk_source']))==sdkproof['closure']
 def sdk_namespace():
  result={}
  for p in Path(q['sdk_source']).rglob('*'):
   if '.git'in p.relative_to(Path(q['sdk_source'])).parts:continue
   assert not p.is_symlink()
   if p.is_file():r=file_record(p);result[p.relative_to(Path(q['sdk_source'])).as_posix()]=dict(bytes=r['size'],sha256=r['sha256'])
  return result
 assert len(sdkproof['namespace'])==5278 and sdk_namespace()==sdkproof['namespace']
 for r in policy['runtime11'].values():assert file_record(Path(r['path']))==r
 assert file_record(Path(policy['cache']['path']))==policy['cache']
 # Decline before any Root ledger/private write when full299 or another IO owner has priority.
 early=Reservations.read_snapshot(base/'report-reservations.sqlite3');assert not any(r['state']=='held'for r in early['leases']),'report_IO_busy_before_bootstrap'
 rootdb=Path(q['root_volume_registry']);created_root_registry=False
 if rootdb.exists():root=Reservations.open_existing(rootdb)
 else:
  assert policy['allow_root_ledger_initialization']is True
  root=Reservations(rootdb,capacity=dict(disk_bytes=4*G),disk_root=base);created_root_registry=True
 assert root.disk_only and root.disk_root==base and root.capacity==dict(disk_bytes=4*G)
 io=Reservations.open_existing(base/'report-reservations.sqlite3');nas=Reservations.open_existing(base/'publication-lock-metadata-reservations.sqlite3')
 assert io.capacity is None and nas.capacity is None
 parentlease=None;iolease=None;naslease=None;binding=None;monitor=None;stop=threading.Event();problems=[];source_snap=None;release_started=False;released=False;closed=False;before=time.monotonic()
 archive=Path(q['archive_root']);data=Path(q['data_root']);request=C/'request.json';dataout=data/'experiments/timelearner'/q['job_id']
 def proc_status(owner):
  try:
   if owner['boot_id']!=Path('/proc/sys/kernel/random/boot_id').read_text().strip():return'boot_changed'
   p=Path('/proc')/str(owner['pid']);f=(p/'stat').read_text().rsplit(')',1)[1].split()
   if f[19]!=owner['start_ticks']:return'pid_reused'
   if f[0]in('Z','X'):return'exited'
   return'identity_live'if str((p/'exe').resolve(strict=True))==owner['executable']and p.stat().st_uid==owner['uid']else'identity_changed'
  except(FileNotFoundError,ProcessLookupError):return'missing'
  except OSError:return'unknown'
 def administrative_bytes():return sum(p.stat().st_blocks*512 for p in(rootdb,rootdb.with_name(rootdb.name+'-wal'),rootdb.with_name(rootdb.name+'-shm'))if p.exists())
 def active_binding():
  if binding is not None:return binding
  if(K/'contained/owned-unit.json').is_file():
   r=load(K/'contained/request.json');assert r['controller']==dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19])
   return contained_process.inspect(K/'contained')['binding']
  return None
 def check_quantities():
  allowed={str(base/'resource-reservations.sqlite3'),q['resource_registry'],q['volume_registry'],q['root_volume_registry']}
  observed={};child=active_binding();child_owner=None;child_closed=False
  if child is not None:
   child_request=load(K/'contained/request.json');child_state=contained_process.inspect(K/'contained')
   assert child_state['binding']==child and child_request['sha256']==child['request_sha256']
   child_owner=dict(pid=child['initial_main_pid'],start_ticks=child['initial_start_ticks'],boot_id=child_request['boot_id'],uid=child_request['uid'],executable=child_request['executable'])
   child_closed=child_state['all_processes_closed']
  for b in(base,Path('/home/user/timelearner-refactor')):
   for p in b.glob('*.sqlite3'):
    c=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=3)
    try:m=dict(c.execute('SELECT key,value FROM metadata'))
    finally:c.close()
    if m.get('schema_version')=='1':continue
    assert str(p)in allowed,'unknown_quantity_registry:'+str(p)
    s=Reservations.read_snapshot(p);observed[str(p)]=s
    for row in s['leases']:
     if row['state']!='held':continue
     if parentlease is not None and row['token']==parentlease['token']:
      assert row['owner']==parentlease['owner']and row['owner_status']=='identity_live';continue
     if child_owner is not None and row['owner']==child_owner and row['job_id'].startswith(q['job_id']):
      # Closed, exactly bound child claims remain counted until their own handoff/recovery.
      assert row['owner_status']=='identity_live'or(child_closed and row['owner_status']in('missing','exited')),'child_quantity_identity_unknown'
      continue
     expected=policy['known_other_held'].get(row['token']);assert expected is not None,'unknown_quantity_owner'
     assert all(row[k]==expected[k]for k in('owner','demands','job_id'))and row['owner_status']==expected['owner_status'],'changed_quantity_owner'
  assert observed[str(base/'resource-reservations.sqlite3')]['capacity']==policy['primary_capacity']
  assert observed[q['resource_registry']]['capacity']==dict(memory_bytes=10*G,disk_bytes=4*G,slots=1)
  assert observed[q['volume_registry']]['capacity']==dict(disk_bytes=16*G)
  assert observed[q['root_volume_registry']]['capacity']==dict(disk_bytes=4*G)
  return observed
 def guard():
  assert not problems,json.dumps(problems,sort_keys=True)
  assert time.monotonic()-before<policy['parent_maximum_seconds']-60,'parent_lifetime_budget'
  m={l.split(':',1)[0]:int(l.split()[1])*1024 for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith(('MemTotal:','MemAvailable:'))}
  assert m['MemTotal']>=32*G+10*G+4*G and m['MemAvailable']>=4*G,'OS_RAM_floor'
  s=check_quantities();primarydisk=s[str(base/'resource-reservations.sqlite3')]['reserved']['disk_bytes']
  assert shutil.disk_usage(base).free>=16*G+4*G+6*G+256*M+primarydisk,'aggregate_Root_disk_floor'
  assert shutil.disk_usage(archive).free>=16*G,'NAS_floor'
  data_floor=q['limits']['minimum_data_free_bytes'];assert data_floor>=16*G
  assert shutil.disk_usage(data).free>=data_floor+s[q['volume_registry']]['reserved']['disk_bytes'],'Data2_aggregate_floor'
  science_bytes=sum(_allocated_output_bytes(p)for p in science_roots if p.exists());data_bytes=_allocated_output_bytes(dataout)if dataout.exists()else 0
  assert science_bytes<=q['limits']['maximum_root_new_bytes']and data_bytes<=q['limits']['maximum_total_data_bytes'],'science_whole_output_cap'
  own=sum(_allocated_output_bytes(p)for p in(C,P,K)if p.exists());admin=administrative_bytes()
  assert own+admin<=32*M-65536 and admin<=8*M,'continuous_bootstrap_Root_cap'
  return dict(UTC=now(),MemAvailable=m['MemAvailable'],bootstrap_bytes=own,Root_ledger_administrative_bytes=admin,primary=s[str(base/'resource-reservations.sqlite3')]['reserved'],auxiliary=s[q['resource_registry']]['reserved'],Data2=s[q['volume_registry']]['reserved'],Root=s[q['root_volume_registry']]['reserved'],free_Root=shutil.disk_usage(base).free)
 def native_directories():
  roots=[dataout,*science_roots];return sorted({p for r in roots if r.exists()for p in r.glob('**/contained/request.json')})
 def stop_owned_native():
  child=active_binding()
  for p in native_directories():
   r=load(p);assert child is not None and r['controller']==dict(pid=child['initial_main_pid'],start_ticks=child['initial_start_ticks'])
   assert r['runtime_fingerprint']==q['runtime_fingerprint'];contained_process.stop(p.parent)
 def all_closed():
  if any(int(v)!=os.getpid()for v in(group/'cgroup.procs').read_text().split()):return False
  if(K/'contained/request.json').exists()and not contained_process.inspect(K/'contained')['all_processes_closed']:return False
  return all(contained_process.inspect(p.parent)['all_processes_closed']for p in native_directories())
 def inventory():
  values={}
  for label,b in [('controls',C),('controller',K),('parent',P)]:
   for p in b.rglob('*'):
    assert not p.is_symlink()
    if p.is_file():values[label+'/'+p.relative_to(b).as_posix()]=file_record(p)
  assert len(values)<=16384 and all(k.isascii()and len(k.encode())<=512 for k in values)and all(r['path'].isascii()and len(r['path'].encode())<=512 for r in values.values())
  return values
 try:
  guard()
  iolease=io.reserve(q['job_id']+'-parent-IO',[dict(path=str(base/'bounded-primary-io'),access='write'),*[dict(path=str(p),access='write')for p in(C,P,K)],dict(path=q['python_source'],access='read'),dict(path=q['sdk_source'],access='read')],ttl_seconds=600)
  parentlease=root.reserve(q['job_id']+'-bootstrap-parent',[dict(path=str(p),access='write')for p in(C,P,K)],ttl_seconds=600,demands=dict(disk_bytes=32*M))
  # Only now may the private source/control/controller/log namespaces appear.
  for p in(C,P,K):p.mkdir()
  for name,b64 in payload.items():
   p=C/name;p.parent.mkdir(parents=True,exist_ok=True)
   with p.open('xb')as f:f.write(base64.b64decode(b64));f.flush();os.fsync(f.fileno())
  write(P/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),cgroup=str(group),invocation_id=os.environ['INVOCATION_ID'],inline_cmdline_sha256=hashlib.sha256(Path('/proc/self/cmdline').read_bytes()).hexdigest()))
  write(P/'continuous-Root-reservation.json',parentlease);write(P/'Root-ledger-initialization.json',dict(created_by_existing_API=created_root_registry,capacity=root.capacity,administrative_bytes_counted_in_bootstrap_cap=True))
  for a in[['init','-q'],['add','--all'],['-c','user.name=TimeLearner Operator','-c','user.email=operator@localhost','commit','-qm','Seal Root-authorized one stock6+48 admission with continuous parent ownership']]:subprocess.run(['git','-C',str(C),*a],check=True,capture_output=True)
  head=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip()
  for name in payload:assert subprocess.check_output(['git','-C',str(C),'cat-file','blob','HEAD:'+name])==(C/name).read_bytes()
  write(P/'control-Git.json',dict(commit=head,all_payload_blobs_equal=True,gitattributes_before_first_add=True))
  naslease=nas.reserve(q['job_id']+'-parent-NAS',[dict(path=str(archive),access='write')],ttl_seconds=600)
  write(P/'IO-reservation.json',iolease);write(P/'NAS-reservation.json',naslease);write(P/'prelaunch.json',guard())
  assert Reservations.read_snapshot(Path(q['resource_registry']))['available']['slots']>=1 and Reservations.read_snapshot(Path(q['resource_registry']))['available']['memory_bytes']>=9*G
  def watch():
   while not stop.wait(5):
    try:
     v=guard();root.heartbeat(parentlease['token'],ttl_seconds=600);io.heartbeat(iolease['token'],ttl_seconds=600);nas.heartbeat(naslease['token'],ttl_seconds=600)
     with(P/'monitor.jsonl').open('a',encoding='utf8')as f:f.write(json.dumps(v)+'\n');f.flush();os.fsync(f.fileno())
    except BaseException as e:
     if not problems:problems.append(dict(error=type(e).__name__,reason=str(e),traceback=traceback.format_exc(),UTC=now()))
     if(K/'contained/request.json').exists():
      try:contained_process.stop(K/'contained');stop_owned_native()
      except BaseException:pass
     return
  monitor=threading.Thread(target=watch,daemon=True);monitor.start()
  py=Path(sys.executable).resolve(strict=True)
  runtime=dict(schema_version=2,source_closure=dict(kind='bounded_Python_coordinator_context',tool_root=q['actor_commit'],control_commit=head,SDK_source_verified=False),executable=file_record(py),app_ini=file_record(request),compiler=file_record(py),resolved_libraries=resolved_libraries(py),loaded_process_files=None,loader_environment={},build_flags=dict(role='Python controller interpreter, not C++ SDK/compiler'))
  runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(K/'Python-runtime.json',runtime)
  binding=contained_process.start(runtime,['-B',str(C/'child.py'),str(request)],Path(q['python_source']),K/'contained',memory_bytes=G,tasks=128,maximum_wall_seconds=policy['child_maximum_seconds'])
  write(P/'child-binding.json',binding)
  while True:
   guard();state=contained_process.inspect(K/'contained')
   if state['all_processes_closed']:break
   time.sleep(5)
  observed_terminal=state;assert observed_terminal['binding']==binding and observed_terminal['all_processes_closed']
  write(P/'child-terminal-state-before-stop.json',observed_terminal)
  stop_owned_native();final=contained_process.stop(K/'contained');assert final['all_processes_closed']and all_closed();closed=True
  stop.set();monitor.join(15);assert not problems
  write(P/'child-final-state.json',final)
  completed=observed_terminal['state'].get('InvocationID')==binding['invocation_id']and observed_terminal['state'].get('ExecMainCode')=='1'and observed_terminal['state'].get('ExecMainStatus')=='0'
  count=len(native_directories());assert not completed or count in policy['expected_native_group_counts']
  if completed:
   terminal=load(policy['science_success_receipt'])
   assert all(terminal.get(k)==v for k,v in policy['science_success_fields'].items())
  assert _source_snapshot(Path(q['python_source']),q['actor_commit'])==actor_before and source_closure(Path(q['sdk_source']))==sdkproof['closure']and sdk_namespace()==sdkproof['namespace']
  for r in policy['runtime11'].values():assert file_record(Path(r['path']))==r
  assert file_record(Path(policy['cache']['path']))==policy['cache']
  write(P/'result.json',dict(completed=completed,native_jobs_started=count,native_jobs_closed=count,scientific_Train_cases_started=0,science_workflow=policy['workflow'],all_native_calls_from_reviewed_production_core_child=True,Python_source_unchanged=True,Cpp_SDK_unchanged=True,full_matrix_acceptance=False,Root_parent_token=parentlease['token'],scientific_verdict=None))
  subprocess.run(['git','-C',str(C),'bundle','create',str(P/'control.bundle'),'--all'],check=True,capture_output=True)
  source_snap=inventory();assert sum(r['size']for r in source_snap.values())<=32*M;refs={};published=0
  for name,r in source_snap.items():
   guard();root.heartbeat(parentlease['token'],ttl_seconds=600);io.heartbeat(iolease['token'],ttl_seconds=600);nas.heartbeat(naslease['token'],ttl_seconds=600);assert published+r['size']<=policy['parent_archive_max_bytes'];ref=store(Path(r['path']),archive);assert file_record(resolve(ref,archive))['sha256']==r['sha256'];refs[name]=dict(source=r,archive_reference=ref);published+=r['size']
  catalogue=dict(kind='stock_psi_parent_bootstrap_handoff',schema_version=1,producer_request=file_record(request),actor_commit=q['actor_commit'],control_commit=head,parent_Root_token=parentlease['token'],child_and_all_native_groups_closed=True,native_jobs_started=count,completed_admission=completed,files=refs,all_parent_private_files_archive_owned=True,Cpp_runtime_source_closure_archival_pending=True,scientific_verdict=None)
  staging=archive/'staging';staging.mkdir(exist_ok=True);catalogue_path=staging/(q['job_id']+'-parent-bootstrap-handoff.json');encoded=(json.dumps(catalogue,indent=2,allow_nan=False)+'\n').encode();assert published+2*len(encoded)<=policy['parent_archive_max_bytes'];write(catalogue_path,catalogue);ref=store(catalogue_path,archive);assert load(resolve(ref,archive))==catalogue
  assert inventory()==source_snap and sum(r['source']['size']for r in refs.values())<=32*M
  # No private Root write is permitted after this verified inventory/release.
  note=json.dumps(dict(kind='stock_psi_parent_bootstrap_handoff',schema_version=1,catalogue_archive_reference=ref),sort_keys=True,separators=(',',':'));assert len(note)<=1024
  release_started=True
  root.release(parentlease['token'],note=note);released=True
 except BaseException as e:
  if(K/'contained/request.json').exists():
   try:contained_process.stop(K/'contained');stop_owned_native()
   except BaseException:pass
  if P.is_dir()and not release_started:write(P/'failure.json',dict(error=type(e).__name__,reason=str(e),traceback=traceback.format_exc(),parent_Root_ownership_retained=True,no_automatic_model_retry=True,scientific_verdict=None))
  raise
 finally:
  stop.set()
  if monitor:monitor.join(15)
  try:closed=all_closed()
  except BaseException:closed=False
  if closed:
   if naslease:nas.release(naslease['token'],note='Own reviewed science/native controller groups closed; original results preserved.')
   if iolease:io.release(iolease['token'],note='Own controller and native groups closed; no automatic science retry.')
  # An unpublished parent Root claim is retained, never released on TTL/death.
main(PAYLOAD)
