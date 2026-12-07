from pathlib import Path
import json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir()
log=(out/'worker.log').open('x',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.TimeLearner.contained_process import inspect
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def namespace(sdk):
 rows={}
 for directory,children,files in os.walk(sdk):
  children[:]=[n for n in children if n!='.git']
  for name in files:
   if name=='.git':continue
   p=Path(directory)/name;assert not p.is_symlink();r=file_record(p);rows[p.relative_to(sdk).as_posix()]=dict(size=r['size'],sha256=r['sha256'])
 return rows
def producer():
 r=subprocess.run(['systemctl','--user','show',q['build_unit'],'-p','LoadState','-p','ActiveState','-p','MainPID','-p','ControlGroup','-p','InvocationID'],capture_output=True,text=True);s=dict(x.split('=',1)for x in r.stdout.splitlines()if'='in x)
 if s.get('LoadState')=='not-found':return False,s
 assert s['InvocationID']==q['build_invocation'],'build_invocation_replaced'
 path=Path('/sys/fs/cgroup')/s.get('ControlGroup','').lstrip('/')/'cgroup.procs'
 return path.is_file()and bool(path.read_text().split()),s
registry=lease=None;stop=threading.Event();thread=None;errors=[]
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 actor=Path(q['actor']);before=_source_snapshot(actor,q['actor_commit']);build=Path(q['build_output']);began=time.monotonic()
 while True:
  assert time.monotonic()-began<q['maximum_dependency_wait_seconds'],'build_dependency_deadline'
  live,state=producer()
  if(build/'failure.json').is_file():raise RuntimeError('native_SDK_dependency_failed:'+load(build/'failure.json')['error'])
  if not live:
   assert(build/'terminal.json').is_file(),'native_SDK_closed_without_success'
   result=load(build/'terminal.json');assert result['execution']=='completed'and result['validity']=='valid'and result['no_recompilation']is True and set(result['variants'])=={'baseline','candidate'} and all(v['original_executable_bytes_preserved']for v in result['variants'].values())
   write(out/'build-dependency-closed.json',dict(kernel=state,terminal=file_record(build/'terminal.json'),producer_immutable_control_commit=q['build_control_commit']));break
  time.sleep(10)
 assert shutil.disk_usage(out).free>=q['minimum_free_bytes']+q['maximum_new_bytes'],'native_gate_root_admission'
 registry=Reservations.open_existing(Path(q['registry']));assert registry.inspect()['reserved']['slots']==0
 resources=[dict(path=str(p),access=a)for p,a in[(actor,'read'),(c,'read'),(out,'write'),(build,'read'),*[(Path(v),'read')for v in q['sdk_sources'].values()],*[(Path(v),'read')for v in q['runtime_roots'].values()]]]
 lease=registry.reserve(q['job_id'],resources,ttl_seconds=7200,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=q['maximum_new_bytes']));write(out/'reservation.json',lease)
 def monitor():
  while not stop.wait(5):
   try:
    registry.heartbeat(lease['token'],ttl_seconds=7200)
    assert shutil.disk_usage(out).free>=q['minimum_free_bytes'],'native_gate_root_floor'
    assert _allocated_output_bytes(out)<=q['maximum_new_bytes'],'native_gate_output_ceiling'
   except BaseException as e:
    errors.append(str(e));write(out/'resource-limit.json',dict(error=str(e),only_owned_processes_stopped=True))
    from Scripts.StructTrain.TimeLearner.contained_process import stop as stop_child
    for variant in ['baseline','candidate']:
     child=out/variant/'process/contained'
     if(child/'request.json').exists():stop_child(child)
    return
 thread=threading.Thread(target=monitor,daemon=True);thread.start();reports={}
 for variant in ['baseline','candidate']:
  expected=load(build/(variant+'-source-namespace.json'));sdk=Path(q['sdk_sources'][variant]);assert namespace(sdk)==expected
  result=run_native_gate(c/(variant+'-specification.json'),out/variant)
  write(out/(variant+'-gate-result.json'),result);assert result['validity']=='valid'and result['inventory']['observed']==34 and not errors
  failures=result['inventory']['failed_test_ids'];assert set(failures)==set(q['expected_baseline_failures']if variant=='baseline'else[]),(variant,failures)
  assert inspect(out/variant/'process/contained')['all_processes_closed']
  assert namespace(sdk)==expected;reports[variant]=result
 assert _source_snapshot(actor,q['actor_commit'])==before;write(out/'source-after.json',before)
 write(out/'terminal.json',dict(execution='completed',validity='valid',paired_complete_native_library_gates=True,cases_per_variant=34,expected_old_quota_failures=2,candidate_failures=0,native_domain_cases_per_variant=10,native_bounded_scheduler_cases_per_variant=4,legacy_delay_ownership_cases_per_variant=18,strict_whole_source_namespace_unchanged=True,all_owned_native_groups_closed=True,scope='Matched full-library integration subset; no cold scientific Train or convergence claim',matched_scientific_AB_accepted=False,new_Train=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),monitor_errors=errors,scientific_verdict=None));raise
finally:
 stop.set()
 if thread is not None:thread.join(timeout=10)
 closed=True
 for variant in ['baseline','candidate']:
  child=out/variant/'process/contained'
  if(child/'request.json').exists():closed=closed and inspect(child)['all_processes_closed']
 if lease is not None and closed:registry.release(lease['token'],note='Both full-library gate units closed, including expected old-code failures; actual scientific A-B remains separate')
