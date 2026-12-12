"""One fixed-model Cal: target+16 foils, one threshold, at most51 windows/2h."""
import sys,json,time,gc,hashlib,importlib.util,traceback
from pathlib import Path
sys.dont_write_bytecode=True
from common import Engineering,read,write,G,B
e=Engineering(Path(__file__).parent);charged_windows=0;started=None
try:
 e.begin();started=time.monotonic();origin=time.time();assert time.time()+7200<e.q['technical_deadline_unix']
 assert e.q['Main_memory_bytes']==12*G and e.q['Native_memory_bytes']==8*G
 e.deadline=min(e.deadline,started+6600)
 write(e.o/'case-start.json',dict(started_unix=origin,whole_case_deadline_unix=origin+7200,maximum_windows=51,archive_reserve_seconds=600))
 from Scripts.StructTrain.TimeLearner.native_evidence import load
 from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
 from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
 from Scripts.StructTrain.TimeLearner.job_source_transport import make_envelope,verify_envelope
 from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
 from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import _artifact_records
 from Scripts.StructTrain.TimeLearner import dendr_evaluation as evaluation
 source_root=B/'readbacks'/e.q['source_Train_job'];previous=read(source_root/'result.json');closed=read(source_root/'terminal.json')
 assert closed['execution']=='completed' and closed['validity']=='valid' and previous['validity']=='valid' and previous['source_join_verified'] and previous['cold_import_verified']
 source_native=source_root/'case/cold-import-native';source=load(source_native/'model.json');audit_physical_model_data(source)
 source_execution=load(source_native/'execution.json');assert source['model_revision']==previous['actual_model_revision'] and source['source_boundary']['sha256']==previous['source_state_sha256'] and source_execution['physical_roundtrip_verified']
 before_source=file_record(source_native/'model.json');corpus=read(e.c/'corpus.json');assert source['configuration']['model']['frequency_hz']==corpus['frequency_hz']==20000
 assert hashlib.sha256((e.c/'source-archive-verified.json').read_bytes()).hexdigest()==e.q['files']['source-archive-verified.json']
 archived=read(e.c/'source-archive-verified.json');assert archived['source_job']==e.q['source_Train_job'] and archived['replica_verified'] and archived['source_namespace_unchanged'] and archived['archive_within_original_case_budget']
 cli=inspect_native_cli(e.manifest,['physical-model-export','physical-model-evaluate'],require_file_source=True);write(e.o/'cli.json',cli)
 write(e.o/'recording-policy.json',dict(format='existing_legacy_physical_file_source',reason='Checked file-source composition with generic recording envelope is not supported; retain complete unchanged physical job and every sample',skip=False,average=False))
 def native(label,job,operation):
  case=e.o/label;case.mkdir();model_path=case/'source-model.json';write(model_path,job['source_model_data'])
  transport=make_envelope(job,model_path,case);write(case/'job.json',transport);write(case/'source-proof.json',verify_envelope(transport,job,model_path,case))
  remaining=e.deadline-time.monotonic()-10;assert remaining>0
  seconds=min(600.,remaining) if operation=='physical-model-export' else remaining
  e.progress(stage=label,source_Train=e.q['source_Train_job'],reserved_windows=charged_windows)
  e.execute(e.manifest,['--app-ini',e.manifest['app_ini']['path'],'--timelearner-'+operation,str(case/'job.json'),'--timelearner-output',str(case/'native')],case/'process',seconds,cooperative=False)
  return case
 def edit(label,model,threshold=None):
  job=dict(kind='timelearner_native_physical_model_conversion_job' if threshold is None else 'timelearner_native_physical_threshold_candidate_job',schema_version=1,implementation_id=model['implementation_id'],source_model_data=model)
  if threshold is None:job.update(conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
  else:job['threshold']=threshold
  job['sha256']=digest(job);case=native(label,job,'physical-model-export');execution=load(case/'native/execution.json');result=load(case/'native/model.json')
  assert execution['sha256']==digest({k:v for k,v in execution.items() if k!='sha256'}) and execution['execution']=='completed' and execution['job_sha256']==job['sha256'] and execution['physical_roundtrip_verified'] and execution['model_sha256']==result['sha256'] and execution['source_model_data_sha256']==model['sha256']
  assert not execution['source_evidence_included'] and not execution['training_certificate_transferred'] and not execution['controller_checkpoint_created'] and not execution['calibration_confirmed']
  _artifact_records(case/'native',execution);audit_physical_model_data(result,frozen=True);return result,case/'native/model.json'
 def measure(phase,model):
  global charged_windows
  job=evaluation.make_job(model,corpus,phase,e.j+'/'+phase);assert len(job['trials'])==17 and charged_windows+17<=51
  charged_windows+=17;write(e.o/('window-budget-'+phase+'.json'),dict(reserved_before_launch=charged_windows,maximum_windows=51,partial_attempts_are_not_zero=True))
  case=native(phase,job,'physical-model-evaluate');result=evaluation.audit_batch(case/'native',job,corpus,phase);write(case/'independent-evaluation.json',result)
  return result,case,job
 base,base_path=edit('conversion',source);high,_=edit('characterisation-threshold',base,100.)
 characterised,case,job=measure('characterisation',high);proposal=evaluation.propose_threshold(case/'native',job,corpus);write(e.o/'threshold-proposal.json',proposal)
 candidate_result=confirmation_result=None;selected,selected_path=base,base_path;calibrated=False
 if proposal['status']=='candidate':
  selected,selected_path=edit('candidate-threshold',base,proposal['threshold'])
  candidate_result,_,_=measure('candidate',selected);confirmation_result,_,_=measure('confirmation',selected)
  calibrated=evaluation.Cal_passed(candidate_result) and evaluation.Cal_passed(confirmation_result)
 assert source_closure(e.sdk)==e.before and file_record(source_native/'model.json')==before_source and not e.errors
 result=dict(kind='dendr_timelearner2_short20k_Cal_result',schema_version=1,execution='completed',validity='valid',source_Train_job=e.q['source_Train_job'],condition_id=previous['condition_id'],variant=previous['variant'],source_model_revision=source['model_revision'],selected_model_revision=selected['model_revision'],selected_model_sha256=selected['sha256'],selected_model_path=str(selected_path),threshold=proposal['threshold'] if calibrated else None,threshold_status='confirmed' if calibrated else proposal['status'] if proposal['status']!='candidate' else 'not_confirmed',Cal_passed=calibrated,candidate_metrics=candidate_result['metrics'] if candidate_result else None,confirmation_metrics=confirmation_result['metrics'] if confirmation_result else None,physical_windows=charged_windows,maximum_physical_windows=51,Train_calls=0,Test_used=False,Test_launched=False,maximum_candidates=1,threshold_rule=evaluation.THRESHOLD_RULE,case_started_unix=origin,whole_case_deadline_unix=origin+7200,model_phase_wall_seconds=time.monotonic()-started,archive_status='pending_bounded_handoff',automatic_retry=False)
 write(e.o/'result.json',result);write(e.o/'archive-handoff.json',dict(case_job=e.j,started_unix=origin,deadline_unix=origin+7200,maximum_archive_seconds=600,preserve_all_source_files=True,Native_closed=True))
 write(e.o/'terminal.json',dict(execution='completed',validity='valid',source_unchanged=True,case=result));e.progress(stage='closed_Cal_pending_archive',Test_launched=False)
except BaseException as error:
 write(e.o/'failure.json',dict(error=repr(error),traceback=traceback.format_exc(),reserved_physical_windows=charged_windows,actual_physical_windows='derive_from_retained_complete_or_partial_primary_never_assume_zero',automatic_retry=False,Train_calls=0,Test_launched=False));raise
finally:e.close()
