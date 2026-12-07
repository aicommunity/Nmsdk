from pathlib import Path
import json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,S,N=map(Path,[q[k]for k in('base','actor','sdk_source','native_output')]);O=B/'readbacks'/q['job_id'];assert not O.exists()and not N.exists();O.mkdir();N.mkdir(parents=True);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification
from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
from Scripts.StructTrain.TimeLearner.contained_process import inspect
def req(v,r):
 if not v:raise ValueError(r)
def load(p):return json.loads(Path(p).read_bytes())
def write(n,v):return write_json_record(O/n,v,output_root=O)
main=disk=lease=dl=thread=None;stop=threading.Event();errors=[];started=time.monotonic()
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'legacy_candidate_worker_changed');P=Path(q['build_readback']);terminal=load(P/'terminal.json')
 state=subprocess.check_output(['systemctl','--user','show',q['build_unit'],'-p','MainPID','-p','ActiveState'],text=True);req(terminal['execution']=='completed'and'MainPID=0\n'in state,'legacy_candidate_build_not_closed')
 record=terminal['manifests']['Test_PulseLib_StorageComponents'];manifest=Path(record['path']);req(file_record(manifest)==record,'legacy_candidate_runtime_manifest_changed');runtime=load(manifest)
 req(runtime['source_closure']==source_closure(S)==terminal['source_closure'],'legacy_candidate_source_closure_changed');req(runtime['source_closure']['root']['head']==q['sdk_root_commit']and runtime['source_closure']['Libraries/Nmsdk-PulseLib']['head']==q['pulse_commit'],'legacy_candidate_wrong_Code')
 source_before=_source_snapshot(S,q['sdk_root_commit']);actor_before=_source_snapshot(A,q['actor_commit'])
 main=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-cadence-os.sqlite3')
 lease=main.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(C,'read'),(A,'read'),(S,'read'),(P,'read'),(Path(runtime['executable']['path']).parent,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=9*1024**3,disk_bytes=32*1024**2))
 dl=disk.reserve(q['job_id'],[dict(path=str(N),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=1024**3));write('reservations.json',dict(main=lease,home=dl))
 def guard():
  req(not errors and time.monotonic()-started<2100 and not(C/'cancel.request').exists(),'legacy_candidate_cancel_wall_or_monitor');req(shutil.disk_usage(B).free>=8*1024**3 and _allocated_output_bytes(O)<=32*1024**2,'legacy_candidate_metadata_floor');req(shutil.disk_usage(N).free>=24*1024**3 and _allocated_output_bytes(N)<=1024**3,'legacy_candidate_output_floor');main.heartbeat(lease['token'],ttl_seconds=1200);disk.heartbeat(dl['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:
    errors.append(repr(e));cancel=N/'gate/process/cancel.request'
    if cancel.parent.is_dir()and not cancel.exists():cancel.write_text('owned candidate resource monitor: '+repr(e)+'\n','utf8')
 thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
 spec=dict(kind='timelearner_native_test_gate',schema_version=6,runtime_manifest=str(manifest),source_root=str(S),expected_test_ids=q['expected_test_ids'],maximum_wall_seconds=1800,asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=8*1024**3,tasks=64),data_inputs=[],artifact_directories={key:'artifact-'+str(i)for i,key in enumerate(sorted(ARTIFACT_ENVIRONMENT))});req(supported_specification(spec),'legacy_candidate_gate_specification');write_json_record(N/'gate.json',spec,output_root=N)
 result=run_native_gate(N/'gate.json',N/'gate');write('native-result.json',result)
 req(result['validity']=='valid'and result['inventory']['expected']==result['inventory']['observed']==20,'legacy_candidate_gate_incomplete');closure=inspect(N/'gate/process/contained');req(closure['all_processes_closed'],'legacy_candidate_native_still_live');write('native-closure.json',closure)
 artifacts=[]
 for topology in('Classic','Branch'):
  for operation in('build_structure','build_bounds','reset_untrained','reset_dataset'):
   matches=list((N/'gate').rglob(topology+'-'+operation+'.json'));req(len(matches)==1,'legacy_candidate_operation_artifact_missing');path=matches[0];value=load(path)
   if result['assertion_status']=='passed':req(value['lifecycle_return']and value['invalid_model']and not value['has_certificate']and value['pulse_counter_unchanged']and value['repaired_build_diagnostic_clear']and value['repaired_pulse_counter']>0,'legacy_candidate_failure_or_repair_contract')
   artifacts.append(dict(file=file_record(path),data=value))
 req(_source_snapshot(S,q['sdk_root_commit'])==source_before and _source_snapshot(A,q['actor_commit'])==actor_before,'legacy_candidate_frozen_source_changed');guard()
 write('terminal.json',dict(execution='completed',validity='valid_native_legacy_lifecycle_and_affected_reset_result',assertion_status=result['assertion_status'],observed_tests=20,new_lifecycle_cases=12,affected_existing_reset_cases=8,failed_test_ids=result['inventory']['failed_test_ids'],native_gate=file_record(O/'native-result.json'),native_closure=file_record(O/'native-closure.json'),operation_artifacts=artifacts,source_closure=runtime['source_closure'],source_runtime_not_updated=True,all_scoped_contracts_passed=result['assertion_status']=='passed',new_scientific_Train=False,whole_plan_complete=False))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 stop.set()
 if thread:thread.join(timeout=15)
 if dl:disk.release(dl['token'],note='Scoped native lifecycle acceptance ended; no scientific retraining.')
 if lease:main.release(lease['token'],note='Exact immutable candidate SDK retained.')
