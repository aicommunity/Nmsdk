import os,sys,json,shutil,threading,traceback,copy,hashlib
from pathlib import Path
control=Path(__file__).resolve().parent;q=json.loads((control/'request.json').read_bytes())
base=Path('/home/user/Nmsdk-experiments');sdk=Path(q['sdk_root']);source=Path(q['python_source']);out=base/'readbacks'/q['job_id']
assert not out.exists() and json.loads((sdk/'terminal.json').read_bytes())['full_sdk_built']
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,snapshot,applied_loader_environment
from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop as stop_native
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job,audit_run_manifest,validate_job
from Scripts.StructTrain.TimeLearner.native_calibration_worker import audit_run_manifest as audit_calibration
from Scripts.StructTrain.TimeLearner.recording_source_jobs import wrap_source_job,snapshot_source_envelope,source_job_scope,CAPABILITY
from Scripts.StructTrain.TimeLearner.recording_policy import wrap_job,default_policy,legacy_policy
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
from Scripts.StructTrain.TimeLearner.learned_evidence import load_case
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_packaged_run_inventory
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
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((sdk,'read'),(source,'read'),(Path(q['loader_library_path']).parents[2],'read'),(control,'read'),(Path(q['fixture_root']),'read'),(out,'write'),(sdk/'runtime','write'))],ttl_seconds=4200,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=q['maximum_new_bytes']))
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
 runtime=snapshot(sdk/'source',executable,inis[0],sdk/'build/CMakeCache.txt');assert runtime['source_closure']['root']['head']==q['cpp_source_commit'];write('runtime.json',runtime)
 policy=dict(kind='timelearner_native_process_policy',schema_version=3,backend='bound_cgroup',memory_bytes=2*1024**3,tasks=64,cooperative_capture=True,scheduling=q['scheduling'])
 from Scripts.StructTrain.TimeLearner import native_calibration_worker as calibration
 from Scripts.StructTrain.TimeLearner.recording_performance import NativePerformanceCapture
 from unittest.mock import patch
 results=[];portable_results=[];portable_root=out/'portable';portable_root.mkdir()
 def native_xml(value):
  if isinstance(value,dict):
   for k,v in value.items():
    if k=='native_xml':yield v
    else:yield from native_xml(v)
  elif isinstance(value,list):
   for v in value:yield from native_xml(v)
 for model in ('Classic','Branch'):
  source_path=Path(q['fixture_root'])/(model+'_2000_N1_learned_boundary_configured_recognition_11_production_calibration_seed_learned_state.json')
  for mode in ('Train','PostTune'):
   pair=[]
   for fmt in ('legacy','nmrec'):
    budget();key=model+'-'+mode+'-'+fmt;destination=out/key;job_path=control/(key+'.json');capture=NativePerformanceCapture(destination/'process',executable)
    with applied_loader_environment(runtime):
     if mode=='Train':
      result=run_job('train',job_path,None,out/'runtime.json',destination,600,process_policy=policy,monitor=capture)
      checked=audit_run_manifest(destination/'run-manifest.json')
     else:
      # Instrument only the normal executor's existing post-job capture hold.
      # All native computation, inputs and audits remain the production ones.
      original_executor=calibration.execute_native
      def measured_executor(*args,**kwargs):return original_executor(*args,**kwargs,monitor=capture)
      with patch.object(calibration,'execute_native',measured_executor):
       result=calibration.run_job(job_path,source_path,out/'runtime.json',destination,600,post_tune=True,process_policy=policy)
      checked=calibration.audit_run_manifest(destination/'run-manifest.json',post_tune=True)
    assert result['execution']=='completed' and result['validity']=='valid' and result['schema_version']==6
    metrics=capture.require_complete();execution=load(destination/'native/execution.json')
    captures={r['path']:load(destination/'native'/r['path']) for r in execution['artifacts'] if r['path'].endswith('capture.json')}
    assert captures and sum(d['samples'] for d in captures.values())>0,'producer_without_actual_samples'
    for name,value in captures.items():validate_capture_digest(value,recognition=name=='recognition-capture.json')
    if mode=='Train':
     state=execution['package_path']
     physical=dict(initial=load(destination/'native/initial-state.json'),xml=list(native_xml(load(destination/'native'/state))))
     fields=('model_revision','model_ticks','model_time_begin','model_time_end','training_outcome','completed_boundary')
    else:
     physical=dict(xml=list(native_xml(load(destination/'native/model.json'))))
     fields=('model_revision','model_ticks','model_time_begin','model_time_end','calibration_status','post_tune_status')
    assert physical['xml'],'producer_missing_physical_snapshot'
    physical['execution']={k:execution[k] for k in fields}
    pair.append(dict(captures=captures,physical=physical));results.append(dict(model=model,mode=mode,format=fmt,run_manifest=file_record(destination/'run-manifest.json'),capture=captures,physical_execution=physical['execution'],performance=metrics,native_import_export_peak_is_bounded_by_whole_process_peak=True))
    portable=portable_root/key;portable.mkdir();manifest=load(destination/'run-manifest.json')
    for record in manifest['artifacts']:
     target=portable/record['path'];target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(destination/record['path'],target)
    shutil.copyfile(destination/'run-manifest.json',portable/'run-manifest.json')
    repeated=(audit_run_manifest(portable/'run-manifest.json') if mode=='Train' else calibration.audit_run_manifest(portable/'run-manifest.json',post_tune=True))
    assert repeated==checked,'producer_portable_audit_changed';portable_results.append(dict(model=model,mode=mode,format=fmt,analysis=repeated));budget()
   assert pair[0]==pair[1],model+'_'+mode+'_physical_or_sample_difference'
 inventory={};manifests={}
 for path in portable_root.rglob('*'):
  if path.is_file():
   record=file_record(path);name=path.relative_to(portable_root).as_posix();inventory[name]=dict(bytes=record['size'],sha256=record['sha256'])
   if path.name=='run-manifest.json':manifests[name]=path.read_bytes()
 inclusion=verify_packaged_run_inventory(inventory,manifests);write('portable-audits.json',dict(runs=portable_results,inclusion=inclusion))
 verify_runtime(runtime);assert source_closure(source)==before
 for name,digest in q['input_hashes'].items():assert file_record(control/name)['sha256']==digest
 assert file_record(Path(__file__))['sha256']==q['driver_sha256'];budget()
 write('ab-result.json',dict(execution='completed',pairs=4,native_jobs=8,runs=results,pre_text_digest_and_physical_snapshots_equal=True,scope='Actual Console Train/PostTune matched fixed-budget pairs; native process VmHWM is a conservative upper bound for contained native model import/export, not an isolated allocator measurement',full_R1_R4_acceptance=False,scientific_verdict=None));accepted=True
except BaseException as error:
 if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()))
 raise
finally:
 end.set()
 if 'thread' in globals():thread.join(timeout=10)
 closed=all(not (p/'request.json').exists() or inspect(p)['all_processes_closed'] for p in scopes())
 if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',all_native_processes_closed=closed,full_R1_R4_acceptance=False,scientific_verdict=None))
 if closed:registry.release(lease['token'],note='Owned calibration A/B native units closed')
