from pathlib import Path
import sys,os,json,gc,shutil,traceback
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);native=Path(q['native'])
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.linux_count_training import declared_count_job
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json,source_closure
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def capture(stage):
 api,k=_kernel();handle=k.OpenProcess(0x101410,False,os.getpid());assert handle
 try:records=[file_record(path)for path in api.modules(handle)]
 finally:k.CloseHandle(handle)
 write(out/(stage+'-loaded-files.json'),records);folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for r in records:
  assert file_record(Path(r['path']))==r;target=folder/r['sha256']
  if not target.exists():shutil.copyfile(r['path'],target)
  observed=file_record(target);assert(observed['size'],observed['sha256'])==(r['size'],r['sha256'])
if '--audit' in sys.argv:
 try:
  before_source=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before_source)
  job=load(native/'train/native/job.json');process=load(native/'train/process/result.json');terminal=load(native/'terminal.json');execution=load(native/'train/native/execution.json')
  assert process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
  assert terminal['job_sha256']==execution['job_sha256']==job['sha256']==q['job_sha256']
  assert execution['completed_boundary']is False and execution['training_outcome']=='budget_exhausted'
  package=native/'train/native'/execution['package_path'];package_record=file_record(package);capture('before')
  audit=audit_execution('train',native/'train/native',job);assert audit['completed_boundary']==execution['completed_boundary']and audit['training_outcome']==execution['training_outcome']and audit['evaluation_verdict']is None
  assert file_record(package)==package_record;write(out/'full-primary-audit.json',audit)
  summary_path=native/'train/native/train_stopped_summary.json';summary_record=file_record(summary_path);d=load(summary_path);h=d.get('historical_summary',d);t=d.get('terminal_event',{})
  compact=dict(kind='timelearner_actual_Classic_Count24_closed_training_readback',schema_version=1,job_sha256=job['sha256'],source_package=package_record,source_summary=summary_record,training_outcome=audit['training_outcome'],completed_boundary=audit['completed_boundary'],terminal={k:t.get(k)for k in('actual_model_epoch','search_terminal_epoch','actual_parameters','search_terminal_parameters','fresh_all_input_verification','status','stopped_outcome','stopped_reason','reason','wall_seconds')},historical={k:h.get(k)for k in('accepted_parameters','actual_parameters','applied_edits','search_probes','composite_counters','final_group_ids','reference_group_ids','outcome','reason','tolerances')},candidate_count=len(h.get('candidates',[])),classification_performed=False,scientific_verdict=None)
  write(out/'compact-training-readback.json',compact);assert file_record(summary_path)==summary_record;del d,h,t,compact;gc.collect()
  projection=project_file(package,out/'physical-model-DATA.json',expected_bytes=package_record['size'],expected_sha256=package_record['sha256'],maximum_source_bytes=4*1024**3,maximum_output_bytes=128*1024**2)
  assert projection['model_revision']==audit['training_audit']['model_revision'];write(out/'physical-projection.json',projection);capture('after')
  after_source=_source_snapshot(source,q['source_commit']);assert before_source==after_source;write(out/'source-after.json',after_source)
  write(out/'worker-terminal.json',dict(execution='completed',validity='valid',full_primary_audit=file_record(out/'full-primary-audit.json'),compact=file_record(out/'compact-training-readback.json'),physical_projection=projection,training_outcome=audit['training_outcome'],completed_boundary=False,native_import_verified=False,classification_performed=False,scientific_verdict=None))
 except BaseException as e:
  write(out/'worker-failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
else:
 try:
  out.mkdir();api,k=_kernel();write(out/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
  controls=Path(q['original_controls']);assert not live(api,k,load(native/'train/process/owned-process.json'));parent=dict(load(controls/'owner.json'),executable=sys.executable);assert not live(api,k,parent)
  runtime=load(controls/'runtime.json');assert source_closure(Path(runtime['windows_source_root']))==runtime['source_closure'];before=_source_snapshot(source,q['source_commit'])
  runtime.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'request.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None);runtime['build_flags']={**runtime['build_flags'],'role':'actual_closed_Classic_cap24_full_primary_audit_and_projection'};runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'audit-runtime.json',runtime)
  with _environment({key:runtime['loader_environment'].get(key)for key in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}):
   result=execute(runtime,['-B','-X','utf8',str(c/'worker.py'),'--audit'],Path(q['base']),out/'process',memory_bytes=16*1024**3,maximum_processes=4,maximum_wall_seconds=2400,lock_file=Path(q['base'])/'locks/windows-native-worker.lock')
  write(out/'process-result.json',result);assert result['returncode']==0 and result['all_processes_closed'];assert _source_snapshot(source,q['source_commit'])==before and load(out/'worker-terminal.json')['validity']=='valid';write(out/'terminal.json',dict(execution='completed',validity='valid',analysis=load(out/'worker-terminal.json'),full_archival_pending=True,scientific_verdict=None))
 except BaseException as e:
  if out.exists():write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None))
  raise
