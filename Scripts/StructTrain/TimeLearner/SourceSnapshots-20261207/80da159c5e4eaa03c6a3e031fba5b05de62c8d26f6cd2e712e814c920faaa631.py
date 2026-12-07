from pathlib import Path
import sys,os,json,subprocess,time,threading,traceback,shutil
sys.dont_write_bytecode=True
C=Path(sys.argv[1]).resolve(strict=True).parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes,_source_snapshot
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop
def require(value,reason):
 if not value:raise ValueError(reason)
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def state(unit):return dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show',unit,'-p','MainPID','-p','InvocationID','-p','ControlGroup'],text=True).splitlines())
def closed(unit,invocation):
 s=state(unit);require(s['InvocationID']in('',invocation),'observer_predecessor_unit_reused')
 if s['MainPID']!='0':return False
 g=Path('/sys/fs/cgroup')/(s['ControlGroup'].lstrip('/')if s['ControlGroup']else'user.slice/user-1000.slice/user@1000.service/app.slice/'+unit)
 return not g.exists()or dict(l.split()for l in(g/'cgroup.events').read_text().splitlines()).get('populated')=='0'
require(q['kind']=='timelearner_observer_functional_baseline'and q['schema_version']==1 and sys.platform=='linux'and B==Path('/home/user/Nmsdk-experiments')and C==B/'requests'/q['job_id']and not O.exists(),'observer_owned_scope')
require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'observer_worker_changed')
g=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
require((g/'memory.max').read_text().strip()==str(q['controller_memory_bytes'])and(g/'memory.swap.max').read_text().strip()=='0','observer_controller_kernel_limits')
O.mkdir();log=(O/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None;finished=threading.Event();errors=[];watcher=None;native=O/'native-gate/process/contained';begun=time.monotonic()
try:
 before=_source_snapshot(A,q['actor_commit'])
 def inputs_unchanged():
  for row in [q['runtime'],*q['source_files']]:require(file_record(Path(row['path']))==row,'observer_bound_input_changed:'+row['path'])
  require(source_closure(Path(q['source_root']))==q['source_closure'],'observer_source_closure_changed')
 inputs_unchanged()
 write(O/'waiting.json',dict(phase='waiting-for-live-science-and-short-primary-archive',predecessors=q['predecessors'],new_Native_calls=0))
 while True:
  require(not(C/'cancel.request').exists()and time.monotonic()-begun<q['maximum_wait_seconds'],'observer_wait_limit_or_cancel')
  ready=True
  for p in q['predecessors']:
   out=Path(p['output']);require(not(out/'failure.json').exists(),'observer_predecessor_failed_no_automatic_retry')
   terminal=out/'terminal.json'
   if not terminal.is_file()or not closed(p['unit'],p['invocation_id']):ready=False;continue
   require(load(terminal)['execution']=='completed','observer_predecessor_not_completed')
  if ready and pool.inspect()['reserved']['slots']==0:break
  time.sleep(5)
 require(shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes'],'observer_disk_admission')
 available=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024
 require(available>=q['controller_memory_bytes']+q['native_memory_bytes']+3*1024**3,'observer_memory_admission')
 resources=coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(Path(q['source_root']),'read'),(Path(q['runtime']['path']).parent,'read'),(O,'write')]])
 while lease is None:
  try:lease=pool.reserve(q['job_id'],resources,ttl_seconds=1200,demands=dict(slots=1,memory_bytes=q['controller_memory_bytes']+q['native_memory_bytes'],disk_bytes=q['maximum_output_bytes']))
  except ReservationError as e:
   if str(e)not in('reservation_capacity_exhausted','reservation_resource_conflict'):raise
   require(time.monotonic()-begun<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'observer_reservation_wait_limit');time.sleep(5)
 write(O/'reservation.json',lease);inputs_unchanged()
 write(O/'predecessors-closed.json',dict(terminals=[file_record(Path(p['output'])/'terminal.json')for p in q['predecessors']],all_groups_closed=True))
 def monitor():
  while not finished.wait(2):
   try:
    require(not(C/'cancel.request').exists(),'observer_cancelled')
    require(shutil.disk_usage(B).free>=q['minimum_free_bytes'],'observer_jump32GiB_floor')
    require(_allocated_output_bytes(O)<=q['maximum_output_bytes'],'observer_output_limit')
    pool.heartbeat(lease['token'],ttl_seconds=1200)
   except BaseException as e:
    errors.append(repr(e))
    if(native/'request.json').exists():stop(native)
    return
 watcher=threading.Thread(target=monitor,daemon=True);watcher.start()
 result=run_native_gate(C/'native-specification.json',O/'native-gate')
 require(not errors,'observer_monitor_failure:'+repr(errors))
 require(result['execution']=='completed'and result['validity']=='valid'and result['assertion_status']=='passed'and result['inventory']['observed']==16,'observer_incomplete_or_failed_native_set')
 require(inspect(native)['all_processes_closed'],'observer_native_group_not_closed')
 inputs_unchanged();require(_source_snapshot(A,q['actor_commit'])==before,'observer_actor_changed')
 write(O/'terminal.json',dict(execution='completed',validity='valid',assertion_status='passed',observed_tests=16,expected_test_ids=q['expected_test_ids'],native_gate=file_record(O/'native-gate/result.json'),junit=file_record(O/'native-gate/native.xml'),source_root_commit=q['source_closure']['root']['head'],PulseLib_commit=q['source_closure']['Libraries/Nmsdk-PulseLib']['head'],runtime_fingerprint=q['runtime_fingerprint'],all_native_groups_closed=True,source_bytes_unchanged=True,source_files=q['source_files'],new_Train=False,candidate_optimization_executed=False,full24_cost_protocol_complete=False,full_burst_AB_speedup_measured=False,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_native_retry=True));raise
finally:
 finished.set()
 if watcher is not None:watcher.join(timeout=10)
 if(native/'request.json').exists()and not inspect(native)['all_processes_closed']:stop(native)
 if lease is not None and(not(native/'request.json').exists()or inspect(native)['all_processes_closed']):pool.release(lease['token'],note='Declared baseline test group closed; outputs retained; not a candidate or speedup acceptance.')
