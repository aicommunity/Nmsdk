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
from Scripts.StructTrain.TimeLearner.recording_performance import NativePerformanceCapture
assert file_record(Path(__file__))['sha256']==q['driver_sha256']
for name,sha in q['input_hashes'].items():assert file_record(control/name)['sha256']==sha
assert os.sched_getaffinity(0)==set(q['scheduling']['cpu_affinity']) and os.getpriority(os.PRIO_PROCESS,0)==q['scheduling']['nice']
assert inspect(base/'controls'/sdk.name/'process')['all_processes_closed']
assert shutil.disk_usage(base).free>=q['minimum_free_bytes']+q['maximum_new_bytes']
registry=Reservations.open_existing(base/'resource-reservations.sqlite3')
# Schema3 native scheduling and this schema2 Main are deliberately explicit.
# A managed-units registry needs a separately admitted compatible policy.
assert not registry.managed_units,'calibration_ab_requires_current_schema2_main'
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((sdk,'read'),(source,'read'),(Path(q['loader_library_path']).parents[2],'read'),(control,'read'),(Path(q['fixture_root']),'read'),(out,'write'))],ttl_seconds=4200,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=q['maximum_new_bytes']))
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
 results=[];portable_results=[]
 jobs=out/'prepared-inputs';jobs.mkdir();portable_root=out/'portable';portable_root.mkdir()
 for model in ('Classic','Branch'):
  original=Path(q['fixture_root'])/(model+'-nmrec')
  audit_calibration(original/'run-manifest.json')
  original_manifest_record=file_record(original/'run-manifest.json')
  original_manifest=load(original/'run-manifest.json');calibration_job=load(original/'input/job.json')
  package=load(original/'native/model.json');source_path=original/original_manifest['source_package_path']
  identifiers=set()
  def collect(value):
   if isinstance(value,dict):
    if value.get('kind')=='nmsdk_recorded_recognition_samples':
     assert value['schema_version']==2;identifiers.add(value['content_id'])
    else:
     for child in value.values():collect(child)
   elif isinstance(value,list):
    for child in value:collect(child)
  collect(package);assert identifiers,'actual_compact_package_has_no_proofs'
  artifacts={r['path']:r for r in load(original/'native/execution.json')['artifacts']}
  declarations=[dict(container={k:artifacts['recording.nmrec'][k] for k in ('path','bytes','sha256')},
     index={k:artifacts['recording-objects/index.jsonl'][k] for k in ('path','bytes','sha256')},
     maximum_index_bytes=1024**3,content_ids=sorted(identifiers))]
  run_id=q['job_id']+'/'+model
  assert len(calibration_job['trials'])==2
  trials=[]
  for repeat in range(50):
   for template in calibration_job['trials']:
    trial=copy.deepcopy(template);trial['run_id']=run_id
    trial['trial_id']=template['trial_id']+'/technical-repeat-'+str(repeat)
    trials.append(trial)
  assert len(trials)==q['expected_trials']
  body=dict(kind='timelearner_native_evaluation_job',schema_version=1,
     owner_class=calibration_job['owner_class'],implementation_id=calibration_job['implementation_id'],
     source_recognition=package,maximum_model_ticks=200000,run_id=run_id,
     coverage_policy='per_trial_windows',criterion=dict(id='post_anchor_target_whole_window_foil_v1',**calibration_job['specification']['criterion']),trials=trials)
  job={**body,'sha256':canonical_model_sha256(body)}
  from Scripts.StructTrain.TimeLearner.recording_prepare import main as prepare_source
  job_path=jobs/(model+'-physical-job.json');job_path.write_text(json.dumps(job,indent=2)+'\n')
  declaration_path=jobs/(model+'-source-declarations.json');declaration_path.write_text(json.dumps(declarations,indent=2)+'\n')
  captures=[];executions=[]
  for fmt in ('legacy','nmrec'):
   budget();key=model+'-'+fmt;prepared=jobs/key
   options=[str(job_path),str(prepared),'--proof-sources',str(declaration_path),
            '--proof-source-root',str(original/'native'),'--maximum-proof-source-bytes',str(q['maximum_input_recording_bytes'])]
   if fmt=='legacy':options.append('--legacy')
   assert prepare_source(options)==0
   path=prepared/'job.json'
   with source_job_scope(path,[CAPABILITY]) as (_,context,_):validate_job('evaluate',job,load_case(source_path),proof_source=context)
   destination=out/key
   performance=NativePerformanceCapture(destination/'process',executable)
   with applied_loader_environment(runtime):
    result=run_job('evaluate',path,source_path,out/'runtime.json',destination,600,process_policy=policy,
                   maximum_input_recording_bytes=q['maximum_input_recording_bytes'],monitor=performance)
   metrics=performance.require_complete()
   assert result['execution']=='completed' and result['validity']=='valid' and result['schema_version']==6
   checked=audit_run_manifest(destination/'run-manifest.json')
   execution=load(destination/'native/execution.json');capture=load(destination/'native/recognition-capture.json')
   validate_capture_digest(capture,recognition=True);assert capture['trials']==q['expected_trials'] and capture['samples']==q['expected_samples']
   captures.append(capture);executions.append(execution)
   portable=portable_root/key;portable.mkdir();manifest=load(destination/'run-manifest.json')
   for row in manifest['artifacts']:
    source_file=destination/row['path'];target=portable/row['path'];target.parent.mkdir(parents=True,exist_ok=True)
    assert file_record(source_file)['sha256']==row['sha256'];shutil.copyfile(source_file,target)
   shutil.copyfile(destination/'run-manifest.json',portable/'run-manifest.json')
   assert audit_run_manifest(portable/'run-manifest.json')==checked
   portable_results.append(dict(model=model,format=fmt,audit=checked,run_manifest=file_record(portable/'run-manifest.json')))
   results.append(dict(model=model,format=fmt,run_manifest=file_record(destination/'run-manifest.json'),
     capture=capture,model_revision=execution['model_revision'],input_content_ids=len(identifiers),performance=metrics,
     native_files=sum(p.is_file() for p in (destination/'native').rglob('*')),native_bytes=sum(p.stat().st_size for p in (destination/'native').rglob('*') if p.is_file()),
     source_calibration_manifest=file_record(original/'run-manifest.json')))
  assert file_record(original/'run-manifest.json')==original_manifest_record
  audit_calibration(original/'run-manifest.json')
  assert captures[0]==captures[1],model+'_pre_text_samples_changed'
  for field in ('model_revision','model_ticks','model_time_begin','model_time_end'):
   assert executions[0][field]==executions[1][field],model+'_'+field+'_changed'
 for model in ('Classic','Branch'):
  old_run=next(r for r in results if r['model']==model and r['format']=='legacy')
  new_run=next(r for r in results if r['model']==model and r['format']=='nmrec')
  assert new_run['native_files']<old_run['native_files'],'many_observation_file_count_not_reduced'
  assert new_run['native_bytes']<old_run['native_bytes'],'many_observation_bytes_not_reduced'
 # Inventory-based publication gate reads every byte independently of manifest metadata.
 inventory={};manifests={}
 for path in portable_root.rglob('*'):
  if path.is_file():
   record=file_record(path);name=path.relative_to(portable_root).as_posix()
   inventory[name]=dict(bytes=record['size'],sha256=record['sha256'])
   if path.name=='run-manifest.json':manifests[name]=path.read_bytes()
 inclusion=verify_packaged_run_inventory(inventory,manifests)
 write('portable-audits.json',dict(runs=portable_results,inclusion=inclusion))
 verify_runtime(runtime);assert source_closure(source)==before
 for name,sha in q['input_hashes'].items():assert file_record(control/name)['sha256']==sha
 assert file_record(Path(__file__))['sha256']==q['driver_sha256'];budget()
 write('ab-result.json',dict(execution='completed',pairs=2,runs=results,pre_text_digest_equal=True,scope='100 actual native Evaluate trials per job, four jobs, fixed technical repeats of two existing source trials. Windows/criteria/frequency/physics retained; portable audits and physical file/byte reduction required. Not independent scientific Test or five-pair performance acceptance',full_R1_R4_acceptance=False,scientific_verdict=None));accepted=True
except BaseException as error:
 if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc()))
 raise
finally:
 end.set()
 if 'thread' in globals():thread.join(timeout=10)
 closed=all(not (p/'request.json').exists() or inspect(p)['all_processes_closed'] for p in scopes())
 if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',all_native_processes_closed=closed,full_R1_R4_acceptance=False,scientific_verdict=None))
 if closed:registry.release(lease['token'],note='Owned calibration A/B native units closed')
