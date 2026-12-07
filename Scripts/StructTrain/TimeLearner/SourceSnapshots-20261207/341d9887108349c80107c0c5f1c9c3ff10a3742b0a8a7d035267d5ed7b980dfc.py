from pathlib import Path
import os,sys,json,time,traceback,subprocess,shutil,threading
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,S,N=map(Path,[q[k]for k in('base','actor','sdk_source','native_output')]);O=B/'readbacks'/q['job_id'];assert not O.exists()and not N.exists();O.mkdir();N.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification
from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
pool=disk=lease=dl=thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
def req(v,r):
 if not v:raise ValueError(r)
def load(p):return json.loads(Path(p).read_bytes())
def write(n,v):return write_json_record(O/n,v,output_root=O)
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'cold_comparison_gate_worker_changed');P=Path(q['build_readback']);t=load(P/'terminal.json');unit=subprocess.check_output(['systemctl','--user','show',q['build_unit'],'-p','MainPID','-p','ActiveState'],text=True);req(t['execution']=='completed'and t['fixture_compiled']and'MainPID=0\n'in unit,'cold_comparison_build_not_closed');mp=Path(t['runtime_manifest']['path']);req(file_record(mp)==t['runtime_manifest'],'cold_comparison_built_manifest_changed');runtime=load(mp);req(runtime['additional_fixture_Git']==q['fixture_Git'],'cold_comparison_fixture_Git_binding_changed');req(source_closure(S)==runtime['source_closure'],'cold_comparison_frozen_sdk_changed');before=_source_snapshot(S,q['sdk_root_commit']);actor_before=_source_snapshot(A,q['actor_commit'])
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-cadence-os.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(S,'read'),(P,'read'),(Path(runtime['executable']['path']).parent,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=9*1024**3,disk_bytes=32*1024**2));dl=disk.reserve(q['job_id'],[dict(path=str(N),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=1024**3));write('reservations.json',dict(main=lease,home=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  req(not errors and time.monotonic()-begun<2100 and not(C/'cancel.request').exists(),'cold_comparison_gate_cancel_wall_or_monitor');req(shutil.disk_usage(B).free>=8*1024**3 and _allocated_output_bytes(O)<=32*1024**2,'cold_comparison_gate_metadata_bounds');req(shutil.disk_usage(N).free>=32*1024**3 and _allocated_output_bytes(N)<=1024**3,'cold_comparison_gate_home_bounds');pool.heartbeat(lease['token'],ttl_seconds=1200);disk.heartbeat(dl['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:
    errors.append(repr(e));cancel=N/'gate/process/cancel.request'
    if cancel.parent.is_dir()and not cancel.exists():cancel.write_text('cold-comparison owned monitor: '+repr(e)+'\n','utf8')
 thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
 spec=dict(kind='timelearner_native_test_gate',schema_version=6,runtime_manifest=str(mp),source_root=str(S),expected_test_ids=q['expected_test_ids'],maximum_wall_seconds=1800,asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=8*1024**3,tasks=64),data_inputs=[],artifact_directories={key:'artifact-'+str(i)for i,key in enumerate(sorted(ARTIFACT_ENVIRONMENT))});req(supported_specification(spec),'cold_comparison_gate_specification_invalid');write_json_record(N/'gate.json',spec,output_root=N);result=run_native_gate(N/'gate.json',N/'gate');write('native-result.json',result)
 req(not errors,'cold_comparison_gate_resource_monitor_errors:'+repr(errors));req(result['validity']=='valid'and result['inventory']['expected']==result['inventory']['observed']==4,'cold_comparison_gate_incomplete_inventory')
 comparisons={}
 for name in('Classic-Ns','Classic-Rs','Branch-Ns','Branch-Rs'):
  paths=list((N/'gate').rglob(name+'/comparison.json'));req(len(paths)<=1,'cold_comparison_duplicate_pair_report')
  if paths:comparisons[name]=dict(report=file_record(paths[0]),data=load(paths[0]))
 req(_source_snapshot(S,q['sdk_root_commit'])==before and _source_snapshot(A,q['actor_commit'])==actor_before,'cold_comparison_gate_sources_changed');guard();write('terminal.json',dict(execution='completed',validity='valid_native_cold_pair_admission_result',native_assertion_status=result['assertion_status'],native_gate=file_record(O/'native-result.json'),comparisons=comparisons,compiled_fixture_Git=q['fixture_Git'],production_library_source_closure=runtime['source_closure'],all_pairs_admitted=result['assertion_status']=='passed'and len(comparisons)==4 and all(v['data']['admitted']for v in comparisons.values()),new_Train=False,scientific_training_result=False,source_runtime_not_updated=True,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True,new_Train=False));raise
finally:
 stop.set()
 if thread:thread.join(timeout=15)
 if dl:disk.release(dl['token'],note='Finite cold-pair Native admission ended; no Train')
 if lease:pool.release(lease['token'],note='Finite cold-pair admission ended; original SDK retained')
