from pathlib import Path
import sys,os,json,time,traceback,shutil,threading,_thread
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);S=Path(q['source_root']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,snapshot,source_closure
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,_environment
from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
from Scripts.StructTrain.TimeLearner.linux_prebuilt_gate_cohort import runtime_files
from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop
def require(v,why):
 if not v:raise ValueError(why)
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
require(C==B/'requests'/q['job_id']and not O.exists(),'recorded_cost_owned_scope');O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
log=(O/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None;done=threading.Event();errors=[];thread=None;rows=[];started=time.monotonic()
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(Path(q['runtime']['path']))==q['runtime'],'recorded_cost_frozen_control')
 cache=Path(q['cmake_cache']);require(file_record(cache)==q['cmake_cache_record']and 'NMSDK_BUILD_RECORDED_MODEL_INPUT_TESTS:BOOL=ON'in cache.read_text(),'recorded_cost_fixture_not_compiled')
 rt=json.loads(Path(q['runtime']['path']).read_bytes());R=Path(rt['executable']['path']).parent;require(source_closure(S)==rt['source_closure'],'recorded_cost_SDK_changed')
 require(int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024>=q['aggregate_memory_bytes']+3*1024**3 and shutil.disk_usage(B).free>=32*1024**3+q['maximum_output_bytes'],'recorded_cost_resource_admission')
 resources=[dict(path=str(p),access=a)for p,a in [(A,'read'),(S,'read'),(C,'read'),(R,'read'),(Path(q['runtime']['path']).parent,'read'),(cache.parent,'read'),(O,'write'),*[(Path(r['path']).parent,'read')for r in q['data_inputs']]]]
 lease=pool.reserve(q['job_id'],coalesce_resource_requests(resources),demands=dict(slots=1,memory_bytes=q['aggregate_memory_bytes'],disk_bytes=q['maximum_output_bytes']),ttl_seconds=1200);write(O/'reservation.json',lease)
 before=_source_snapshot(A,q['actor_commit']);original=runtime_files(R)
 def guard():
  require(not(C/'cancel.request').exists()and not errors and time.monotonic()-started<q['maximum_campaign_seconds'],'recorded_cost_cancel_or_campaign')
  require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=q['maximum_output_bytes'],'recorded_cost_disk_bound');pool.heartbeat(lease['token'],ttl_seconds=1200)
 def watch():
  while not done.wait(5):
   try:guard()
   except BaseException as e:errors.append(repr(e));_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start()
 for phase in q['phases']:
  guard();P=O/phase;P.mkdir();copy=P/'runtime';shutil.copytree(R,copy,symlinks=False);require(runtime_files(copy)==original,'recorded_cost_private_copy_changed')
  search=sorted({str(p.parent)for p in copy.rglob('*.so*')if p.is_file()})
  with _environment(dict(rt['loader_environment'],LD_LIBRARY_PATH=':'.join([*search,str(copy)]))):manifest=snapshot(S,copy/Path(rt['executable']['path']).name,copy/Path(rt['app_ini']['path']).name,cache)
  write(P/'runtime.json',manifest)
  spec=dict(kind='timelearner_native_test_gate',schema_version=6,runtime_manifest=str(P/'runtime.json'),source_root=str(S),expected_test_ids=['NativeRecordedRecoveryArchive.ElderExportCost'+phase],maximum_wall_seconds=q['native_wall_seconds'],asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=q['native_memory_bytes'],tasks=64),data_inputs=q['data_inputs'],artifact_directories={key:'artifact-'+str(i)for i,key in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
  write(P/'specification.json',spec);pending=O/'progress.pending.json';write(pending,dict(phase=phase,completed_phases=len(rows),new_Train=False));os.replace(pending,O/'progress.json')
  try:result=run_native_gate(P/'specification.json',P/'gate')
  except Exception as e:
   write(P/'adapter-failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));result=dict(validity='invalid',assertion_status='unknown',reason=repr(e))
  group=P/'gate/process/contained'
  if(group/'request.json').exists():require(inspect(group)['all_processes_closed'],'recorded_cost_native_still_live')
  require(runtime_files(copy)==original,'recorded_cost_runtime_written')
  row=dict(phase=phase,validity=result.get('validity'),assertion_status=result.get('assertion_status'),reason=result.get('reason'),primary_output=str(P/'gate/native'),new_training=False)
  write(P/'phase-result.json',row);rows.append(row);guard()
 require(_source_snapshot(A,q['actor_commit'])==before and runtime_files(R)==original and source_closure(S)==rt['source_closure'],'recorded_cost_original_source_changed')
 write(O/'terminal.json',dict(execution='completed',phases=rows,new_Train=False,source_raw_bytes=780192621,source_raw_sha256=q['source_raw_sha256'],original_cold_export_peak_measured=False,all_owned_native_groups_closed=True,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),completed_phases=rows,monitor_errors=errors,new_Train=False));raise
finally:
 done.set()
 if thread is not None:thread.join(timeout=10)
 closed=True
 for phase in q['phases']:
  group=O/phase/'gate/process/contained'
  if(group/'request.json').exists():
   state=inspect(group)
   if not state['all_processes_closed']:state=stop(group)
   closed=closed and state['all_processes_closed']
 if lease is not None and closed:pool.release(lease['token'],note='Recorded public export operations closed; no model ticks or new Train.')
