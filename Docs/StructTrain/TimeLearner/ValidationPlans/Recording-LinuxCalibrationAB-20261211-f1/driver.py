import os,sys,json,shutil,threading,traceback
from pathlib import Path
control=Path(__file__).resolve().parent;q=json.loads((control/'request.json').read_bytes())
base=Path('/home/user/Nmsdk-experiments');sdk=Path(q['sdk_root']);source=sdk/'source';out=base/'readbacks'/q['job_id']
assert not out.exists() and json.loads((sdk/'terminal.json').read_bytes())['full_sdk_built']
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,snapshot,applied_loader_environment
from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop as stop_native
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.native_calibration_worker import run_job,audit_run_manifest
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.recording_audit import validate_capture_digest
assert file_record(Path(__file__))['sha256']==q['driver_sha256']
for name,sha in q['input_hashes'].items():assert file_record(control/name)['sha256']==sha
assert os.sched_getaffinity(0)==set(q['scheduling']['cpu_affinity']) and os.getpriority(os.PRIO_PROCESS,0)==q['scheduling']['nice']
assert inspect(base/'controls'/sdk.name/'process')['all_processes_closed']
assert shutil.disk_usage(base).free>=q['minimum_free_bytes']+q['maximum_new_bytes']
registry=Reservations.open_existing(base/'resource-reservations.sqlite3')
# Schema3 native scheduling and this schema2 Main are deliberately explicit.
# A managed-units registry needs a separately admitted compatible policy.
assert not registry.managed_units,'calibration_ab_requires_current_schema2_main'
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((sdk,'read'),(Path(q['loader_library_path']).parents[2],'read'),(control,'read'),(Path(q['fixture_root']),'read'),(out,'write'))],ttl_seconds=4200,demands=dict(slots=1,memory_bytes=3*1024**3,disk_bytes=q['maximum_new_bytes']))
end=threading.Event();errors=[];accepted=False

def write(name,value):
 with (out/name).open('x') as stream:json.dump(value,stream,indent=2);stream.write('\n')
def scopes():return list(out.glob('*/process/contained'))
def budget():
 assert not errors,errors
 assert _allocated_output_bytes(out)<q['maximum_new_bytes'],'calibration_ab_output_budget'
 assert shutil.disk_usage(base).free>=q['minimum_free_bytes'],'calibration_ab_disk_floor'
def heartbeat():
 while not end.wait(3):
  try:registry.heartbeat(lease['token'],ttl_seconds=4200);budget()
  except BaseException as error:
   errors.append(str(error))
   for path in scopes():
    if (path/'request.json').exists():stop_native(path)
   return
try:
 out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=heartbeat,daemon=True);thread.start()
 before=source_closure(source);assert before['root']['head']==q['source_commit']
 executable=Path(json.loads((sdk/'executables.json').read_bytes())['NeuroModelerConsole']['executable']['path'])
 inis=list((sdk/'runtime').rglob('NeuroModelerConsole.ini'));assert len(inis)==1
 os.environ['LD_LIBRARY_PATH']=q['loader_library_path']
 runtime=snapshot(source,executable,inis[0],sdk/'build/CMakeCache.txt');write('runtime.json',runtime)
 policy=dict(kind='timelearner_native_process_policy',schema_version=3,backend='bound_cgroup',memory_bytes=2*1024**3,tasks=64,cooperative_capture=True,scheduling=q['scheduling'])
 results=[]
 for model in ('Classic','Branch'):
  captures=[];executions=[]
  for fmt in ('legacy','nmrec'):
   budget();key=model+'-'+fmt;job=control/(key+'.json');destination=out/key
   files=list(Path(q['fixture_root']).glob(model+'*learned_state.json'));assert len(files)==1
   with applied_loader_environment(runtime):
    result=run_job(job,files[0],out/'runtime.json',destination,600,process_policy=policy)
   assert result['execution']=='completed' and result['validity']=='valid' and result['schema_version']==6
   audited=audit_run_manifest(destination/'run-manifest.json');assert audited is not None
   execution=load(destination/'native/execution.json');capture=load(destination/'native/recognition-capture.json')
   validate_capture_digest(capture,recognition=True);assert capture['trials']==4 and capture['samples']>0
   captures.append(capture);executions.append(execution)
   results.append(dict(model=model,format=fmt,run_manifest=file_record(destination/'run-manifest.json'),capture=capture,calibration_status=execution['calibration_status'],model_revision=execution['model_revision']))
  assert captures[0]==captures[1],model+'_pre_text_samples_changed'
  for key in ('model_revision','calibration_status','model_ticks','model_time_begin','model_time_end'):
   assert executions[0][key]==executions[1][key],model+'_'+key+'_changed'
 verify_runtime(runtime);assert source_closure(source)==before
 for name,sha in q['input_hashes'].items():assert file_record(control/name)['sha256']==sha
 assert file_record(Path(__file__))['sha256']==q['driver_sha256'];budget()
 write('ab-result.json',dict(execution='completed',pairs=2,runs=results,pre_text_digest_equal=True,scope='one functional calibration pair per model; not five-pair performance acceptance',full_R1_R4_acceptance=False,scientific_verdict=None));accepted=True
except BaseException as error:
 if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()))
 raise
finally:
 end.set()
 if 'thread' in globals():thread.join(timeout=10)
 closed=all(not (p/'request.json').exists() or inspect(p)['all_processes_closed'] for p in scopes())
 if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',all_native_processes_closed=closed,full_R1_R4_acceptance=False,scientific_verdict=None))
 if closed:registry.release(lease['token'],note='Owned calibration A/B native units closed')
