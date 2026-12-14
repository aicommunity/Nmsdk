"""Finite canonical reference captures; no search measurements or automatic retry."""
import sys,json,time,gc,hashlib,traceback,subprocess,shutil,importlib.util,signal
from pathlib import Path
sys.dont_write_bytecode=True
from common import Engineering,read,write,G,B
e=Engineering(Path(__file__).parent)
try:
 e.begin()
 for filename in e.q.get('reader_overrides',['terminal_execution_evidence.py']):
  override=e.c/filename;name='Scripts.StructTrain.TimeLearner.'+override.stem
  spec=importlib.util.spec_from_file_location(name,override);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
 from Scripts.StructTrain.TimeLearner.native_evidence import load
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job,audit_execution
 from Scripts.StructTrain.TimeLearner.native_characterization import prepare_subset_job,audit_execution as audit_probe
 from Scripts.StructTrain.TimeLearner.stopped_evidence import load_case
 from Scripts.StructTrain.TimeLearner.artifact_context import artifact_scope
 from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
 from Scripts.StructTrain.TimeLearner.recording_run import prepare,summary
 from Scripts.StructTrain.TimeLearner.recording_policy import default_policy
 from Scripts.StructTrain.TimeLearner.job_source_transport import make_envelope,verify_envelope
 from Scripts.StructTrain.TimeLearner.runtime import applied_loader_environment,file_record,source_closure
 from Scripts.StructTrain.TimeLearner.contained_runner import execute
 from Scripts.StructTrain.TimeLearner.contained_process import inspect,resource_usage
 cli=inspect_native_cli(e.manifest,['train','probe'],require_file_source=True);write(e.o/'cli.json',cli)
 gate=read(e.c/'runtime-gate.json');assert gate['admitted_reference_screen'] and gate['maximum_scientific_Train_calls']==6
 case_deadline=None
 original_monitor=e.monitor
 def monitor(*_):
  original_monitor()
  assert case_deadline is None or time.monotonic()<case_deadline,'reference_case_30min_deadline'
 e.monitor=monitor
 def invoke(case,label,operation,job,seconds,source=None):
  monitor();assert case_deadline-time.monotonic()>=seconds+15,'insufficient_case_closure_reserve'
  if source is not None:
   # Probe has no checked-file-source capability. Its complete, resolved,
   # self-contained stopped package stays inside the signed native job.
   write(case/(label+'-source-proof.json'),dict(source_file=file_record(source),source_stopped_sha256=job['source_stopped']['sha256'],transport='complete_self_contained_native_probe',source_evidence_omitted=False))
  envelope=prepare(job,default_policy(),operation,cli,contained=True,file_source=False)
  path=case/(label+'-job.json');write(path,envelope);process=case/(label+'-process');directory=case/(label+'-native')
  e.progress(stage=label,case=case.name)
  e.parent_memory(e.q['Main_memory_bytes']-e.q['Native_memory_bytes']);e.native.append(process)
  with applied_loader_environment(e.manifest):
   result=execute(e.manifest,['--app-ini',e.manifest['app_ini']['path'],'--timelearner-'+operation,str(path),'--timelearner-output',str(directory)],Path(e.manifest['executable']['path']).parent,process,seconds,memory_bytes=e.q['Native_memory_bytes'],tasks=256,cooperative_capture=True,monitor=monitor,resource_usage=True)
  write(case/(label+'-process-closed.json'),result);write(case/(label+'-resources.json'),resource_usage(process/'contained'))
  assert result['all_processes_closed'] and result['runtime_provenance']=='loaded_files_captured'
  assert (result['execution']=='completed' and result['returncode']==0) or (result['execution']=='process_error' and result['returncode']==2 and (directory/'execution.json').is_file())
  e.parent_memory(e.q['Main_memory_bytes']);write(case/(label+'-recording-audit.json'),summary(directory,job,envelope,auditable=True))
  return directory
 def carrier(directory,package_path,target):
  target.mkdir();source=directory/package_path;out=target/Path(package_path).name
  for name in ('recording.nmrec','recording.nmrec.index'):
   if (directory/name).is_file():shutil.copyfile(directory/name,target/name);assert file_record(target/name)['sha256']==file_record(directory/name)['sha256']
  with artifact_scope(directory) as scope:
   if source.is_file():shutil.copyfile(source,out)
   else:scope.resolver.materialize(scope.reference(source),out)
  write(target.parent/'input-carrier-proof.json',dict(original_execution=file_record(directory/'execution.json'),package=file_record(out),producer_modified=False,input_carrier_not_producer=True))
  return out
 results=[];failures=[];(e.o/'cases').mkdir()
 for declaration in e.q['cases']:
  case=e.o/'cases'/declaration['case_id'];case.mkdir();reuse=e.q.get('reuse_first') if declaration==e.q['cases'][0] else None
  start=time.monotonic() if reuse is None else time.monotonic()-(time.time()-reuse['started_unix']);case_deadline=start+1800
  write(case/'case-start.json',dict(started_unix=time.time(),maximum_wall_seconds=1800,maximum_windows=28,maximum_reference_windows=24,search_permitted=False,reference_capture_CLI_calls=1,scientific_search_Train_calls=0))
  try:
   job=read(e.c/declaration['job']);validate_job('train',job)
   if reuse:
    original=B/'readbacks'/reuse['job_id']/'cases'/case.name;directory=original/'references-native'
    assert read(original/'references-process-closed.json')['all_processes_closed']
    with artifact_scope(directory):assert load(directory/'job.json')==job
   else:directory=invoke(case,'references','train',job,1200)
   proof=audit_execution('train',directory,job);write(case/'independent-references.json',proof);del proof;gc.collect()
   with artifact_scope(directory):
    execution=load(directory/'execution.json');package=load(directory/execution['package_path']);history=package.get('historical_state',package)
    count=int(execution['native_execution_counts']['native_trials']);records=history['measurement_archive']['records']
    assert 0<count<=24 and len(records)<=4
    assert all(r['purpose']=='reference' for r in records),'search_measurement_forbidden'
    expected=[dict(length=v['attachment'],synapses=v['synapses'],resistance=v['resistance']) for v in job['configuration']['model']['inputs']]
    assert package['trained_inputs']==expected and history['trained_inputs']==expected,'initial_graph_parameters_changed'
    reference_complete=history['reference_complete'];reason=package['reason'];outcome=package['training_outcome'];revision=package['model_revision']
    reference_summary=[{k:r[k] for k in ('group_id','purpose','group_state','complete_group','consumed','rejection_reason','logical_request') if k in r} for r in records]
   source=carrier(directory,execution['package_path'],case/'input-carrier')
   diagnostics=[]
   with artifact_scope(directory):
    source_case=load_case(directory/execution['package_path'])
    for ordinal in range(4):
     if reuse and ordinal==0:
      target=original/'single-0-native'
      assert read(original/'single-0-process-closed.json')['all_processes_closed']
      with artifact_scope(target):probe=load(target/'job.json')
      assert probe['source_stopped']['sha256']==source_case[0]['sha256'] and probe['presentation']==dict(kind='stimulus_subset_characterization',source_ordinals=[0]) and probe['probe']['input_index']==0
     else:
      probe=prepare_subset_job(source_case,0,e.j+'/'+case.name+'/single-'+str(ordinal),[ordinal],maximum_wall_seconds=60,channel_diagnostics=True)
      target=invoke(case,'single-'+str(ordinal),'probe',probe,90,source=source)
     audited=audit_probe(target);write(case/('single-'+str(ordinal)+'-independent.json'),audited)
     with artifact_scope(target):
      actual=load(target/'execution.json');assert actual['execution']=='completed' and actual['model_unchanged'] and not actual['training_started'] and not actual['search_executed']
     diagnostics.append(dict(source_ordinal=ordinal,input_index=0,model_unchanged=True,training_started=False,execution=actual['execution']))
   assert count+len(diagnostics)<=28 and time.monotonic()<case_deadline
   row=dict(case_id=case.name,execution='completed',validity='valid',frequency_hz=20000,reference_complete=reference_complete,reason=reason,training_outcome=outcome,model_revision=revision,reference_windows=count,diagnostic_windows=len(diagnostics),physical_windows=count+len(diagnostics),reference_groups=reference_summary,diagnostics=diagnostics,search_physical_windows=0,scientific_search_Train_calls=0,reference_capture_CLI_calls=1,initial_parameters_unchanged=True,wall_seconds=time.monotonic()-start,reused_physical_windows=25 if reuse else 0,new_physical_windows=3 if reuse else count+len(diagnostics),original_source_controller=reuse['job_id'] if reuse else None)
   write(case/'result.json',row);results.append(row)
  except BaseException as error:
   row=dict(case_id=case.name,execution='technical_incomplete',error=repr(error),traceback=traceback.format_exc(),automatic_retry=False,scientific_search_Train_calls=0)
   write(case/'failure.json',row);failures.append(row);break
  finally:
   case_deadline=None;gc.collect();e.parent_memory(e.q['Main_memory_bytes']);monitor()
 assert source_closure(e.sdk)==e.before and not e.errors
 write(e.o/'terminal.json',dict(execution='completed',validity='valid' if not failures else 'technical_incomplete',source_unchanged=True,cases=results,failures=failures,scientific_search_Train_calls=0,automatic_retry=False))
 e.progress(stage='closed_reference_screen',completed=len(results),technical_incomplete=len(failures))
except BaseException as error:e.failure(error);raise
finally:e.close()
