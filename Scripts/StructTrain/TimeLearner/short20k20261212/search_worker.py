"""One preselected F/F1/F5 case, <=512 windows, no retry; archive handoff in2h."""
import sys,json,time,gc,hashlib,shutil,importlib.util,traceback
from pathlib import Path
sys.dont_write_bytecode=True
from common import Engineering,read,write,G
e=Engineering(Path(__file__).parent);train_invoked=False;case_start=None
try:
 e.begin();case_start=time.monotonic();case_origin=time.time();policy=e.q['phase_policy']
 assert policy['total_seconds']==7200 and e.q['Main_memory_bytes']==24*G and e.q['Native_memory_bytes']==16*G
 assert time.time()+7200<e.q['technical_deadline_unix']
 model_deadline=min(e.deadline,case_start+6600)
 e.deadline=min(model_deadline,case_start+4800)
 for filename in e.q['reader_overrides']:
  name='Scripts.StructTrain.TimeLearner.'+Path(filename).stem;spec=importlib.util.spec_from_file_location(name,e.c/filename);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
 from Scripts.StructTrain.TimeLearner.native_evidence import load
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job,audit_execution
 from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
 from Scripts.StructTrain.TimeLearner.recording_run import prepare,summary
 from Scripts.StructTrain.TimeLearner.recording_policy import default_policy
 from Scripts.StructTrain.TimeLearner.artifact_context import artifact_scope
 from Scripts.StructTrain.TimeLearner.runtime import file_record,applied_loader_environment,source_closure
 from Scripts.StructTrain.TimeLearner.contained_runner import execute
 from Scripts.StructTrain.TimeLearner.contained_process import resource_usage
 from Scripts.StructTrain.TimeLearner.job_source_transport import make_envelope,verify_envelope
 from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
 from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
 from Scripts.StructTrain.TimeLearner import dendr_training_phase_budget as budget,dendr_postrestore as postrestore
 assert policy==budget.short_profile();job=read(e.c/'train-job.json');validate_job('train',job)
 assert job['configuration']['maximum_wall_seconds']==3600 and job['configuration']['model']['frequency_hz']==20000
 assert job['configuration']['composite_measurement']['attempt_limits']['maximum_native_probes']==450
 assert job['configuration']['search']['tolerances']['amplitude_relative']==e.q['relative_tolerance']
 selection=read(e.c/'selected-condition.json');assert selection['reference_complete'] and selection['selection_closed_without_Test']
 cli=inspect_native_cli(e.manifest,['preflight','train','physical-model-export','probe'],require_file_source=True);write(e.o/'cli.json',cli)
 case=e.o/'case';case.mkdir();write(case/'case-start.json',dict(started_unix=case_origin,whole_case_deadline_unix=case_origin+7200,model_phase_deadline_unix=case_origin+6600,archive_reserve_seconds=600,maximum_physical_windows=512,maximum_Train_CLI_calls=1,selected_condition=selection['case_id'],variant=e.q['variant']))
 def invoke(label,operation,inner,seconds,*,record=False):
  e.monitor();assert seconds>=1 and e.deadline-time.monotonic()>=seconds
  actual=prepare(inner,default_policy(),operation,cli,contained=True,file_source=False) if record else inner
  path=case/(label+'-job.json');write(path,actual);directory=case/(label+'-native');process=case/(label+'-process')
  e.progress(stage=label,condition=selection['case_id'],variant=e.q['variant'])
  e.parent_memory(8*G);e.native.append(process)
  with applied_loader_environment(e.manifest):
   result=execute(e.manifest,['--app-ini',e.manifest['app_ini']['path'],'--timelearner-'+operation,str(path),'--timelearner-output',str(directory)],Path(e.manifest['executable']['path']).parent,process,seconds,memory_bytes=16*G,tasks=256,cooperative_capture=True,monitor=e.monitor,resource_usage=True)
  write(case/(label+'-process-closed.json'),result);write(case/(label+'-resources.json'),resource_usage(process/'contained'))
  assert result['all_processes_closed'] and result['runtime_provenance']=='loaded_files_captured'
  assert (result['execution']=='completed' and result['returncode']==0) or (operation=='train' and result['execution']=='process_error' and result['returncode']==2 and (directory/'execution.json').is_file())
  e.parent_memory(24*G)
  if record:write(case/(label+'-recording-audit.json'),summary(directory,inner,actual,auditable=True))
  return directory
 # This is the selected scientific case's ordinary zero-tick initialization,
 # charged to its2h clock; it adds no engineering window case or model window.
 preflight=invoke('initial-preflight','preflight',job,120)
 preflight_proof=audit_execution('preflight',preflight,job);write(case/'independent-preflight.json',preflight_proof)
 assert preflight_proof['model_revision']==selection['initial_model_revision'] and preflight_proof['training_started'] is False
 remaining=case_start+4800-time.monotonic();train_seconds=min(4200.,remaining-600.)
 assert train_seconds>=3600,'insufficient_original_search_and_export_phase'
 train_invoked=True;directory=invoke('train','train',job,train_seconds,record=True)
 trained=audit_execution('train',directory,job);write(case/'independent-training.json',trained);del trained;gc.collect()
 with artifact_scope(directory):
  execution=load(directory/'execution.json');package=load(directory/execution['package_path']);history=package.get('historical_state',package)
  count=int(execution['native_execution_counts']['native_trials']);assert 0<=count<=450 and count+60<=512
  complete=history['reference_complete'];reason=package['reason'];outcome=package['training_outcome'];model_revision=package['model_revision'];source_sha=package['sha256']
 carrier=case/'cold-input-carrier';carrier.mkdir();source=directory/execution['package_path'];source_path=carrier/Path(execution['package_path']).name
 for filename in ('recording.nmrec','recording.nmrec.index'):
  if (directory/filename).is_file():
   shutil.copyfile(directory/filename,carrier/filename);assert file_record(directory/filename)['sha256']==file_record(carrier/filename)['sha256']
 with artifact_scope(directory) as scope:
  if source.is_file():shutil.copyfile(source,source_path)
  else:scope.resolver.materialize(scope.reference(source),source_path)
 write(case/'input-carrier-proof.json',dict(original_execution=file_record(directory/'execution.json'),package=file_record(source_path),producer_modified=False,input_carrier_not_producer=True))
 package=load(source_path);conversion=dict(kind='timelearner_native_physical_model_export_job',schema_version=1,implementation_id=job['implementation_id'],source_state=package);conversion['sha256']=digest(conversion)
 transport=make_envelope(conversion,source_path,case);write(case/'cold-envelope-proof.json',verify_envelope(transport,conversion,source_path,case));source_record=file_record(source_path);del package,history,conversion;gc.collect()
 cold_seconds=min(600.,case_start+4800-time.monotonic()-2);cold=None;final=None;final_status='not_run_export_phase_exhausted'
 if cold_seconds>=1:
  cold_dir=invoke('cold-import','physical-model-export',transport,cold_seconds);cold=load(cold_dir/'execution.json');model=load(cold_dir/'model.json');audit_physical_model_data(model)
  assert cold['execution']=='completed' and cold['physical_roundtrip_verified'] and not cold['controller_checkpoint_created'] and not cold['training_certificate_transferred']
  assert cold['source_boundary']['sha256']==source_sha and cold['model_revision']==model_revision==model['model_revision'] and cold['model_sha256']==model['sha256']
  assert file_record(source_path)==source_record
  e.deadline=model_deadline
  admission=budget.postrestore_admission(policy,case_start,time.monotonic(),references_complete=complete);write(case/'final-admission.json',admission);final_status=admission['status']
  if admission['admitted']:
   final_job=budget.postrestore_job(postrestore.make_job(model,e.j+'/fresh-final',passes=2),policy);write(case/'final-inner-job.json',final_job)
   write(case/'final-recording-policy.json',dict(interface='existing_bare_postrestore',all_frames=True,skip=False,average=False))
   del model;gc.collect();final_dir=invoke('fresh-final','probe',final_job,min(admission['maximum_wall_seconds'],model_deadline-time.monotonic()-1))
   final=postrestore.audit(final_dir,final_job);write(case/'independent-final.json',final)
   assert final['physical_windows']==60 and final['all_csvs_and_native_groups_independently_recomputed'] and final['full_graph_checked_after_every_window'];final_status='completed_two_fresh_passes'
 e.deadline=model_deadline
 assert source_closure(e.sdk)==e.before and not e.errors and time.monotonic()-case_start<6600
 result=dict(kind='dendr_timelearner2_short20k_search_case_result',schema_version=1,condition_id=selection['case_id'],variant=e.q['variant'],execution='completed',validity='valid',source_join_verified=True,initial_model_revision=selection['initial_model_revision'],actual_model_revision=model_revision,source_state_sha256=source_sha,reference_complete=complete,training_outcome=outcome,training_reason=reason,Train_CLI_calls=1,train_physical_windows=count,final_physical_windows=60 if final else 0,total_physical_windows=count+(60 if final else 0),maximum_physical_windows=512,cold_import_verified=cold is not None,final_status=final_status,criteria=final['criteria'] if final else None,automatic_retry=False,case_started_unix=case_origin,model_phase_wall_seconds=time.monotonic()-case_start,archive_status='pending_bounded_handoff',whole_case_deadline_unix=case_origin+7200,maximum_archive_seconds=600,Cal_started=False,Test_started=False)
 write(e.o/'result.json',result)
 write(e.o/'archive-handoff.json',dict(case_job=e.j,started_unix=case_origin,deadline_unix=case_origin+7200,maximum_archive_seconds=600,preserve_all_source_files=True,Native_closed=True,source_states_in_result=True))
 write(e.o/'terminal.json',dict(execution='completed',validity='valid',source_unchanged=True,scientific_Train_calls=1,archive_status='pending_bounded_handoff',case=result))
 e.progress(stage='closed_search_and_fresh_measurements_pending_archive')
except BaseException as error:
 write(e.o/'failure.json',dict(error=repr(error),traceback=traceback.format_exc(),automatic_retry=False,Train_CLI_calls=int(train_invoked),physical_windows='read_retained_native_execution_or_capture_no_zero_substitution',budget_charge_windows=512 if train_invoked else 0,case_started_unix=None if case_start is None else case_origin,archive_source_files_preserved=True))
 raise
finally:e.close()
