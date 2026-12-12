"""One prelocked Test257/Historical8/Cold1; no threshold or variant choice."""
import sys,time,gc,hashlib,traceback
from pathlib import Path
sys.dont_write_bytecode=True
from common import Engineering,read,write,G,B
e=Engineering(Path(__file__).parent);charged=0;origin=None
try:
 e.begin();begun=time.monotonic();origin=time.time();assert origin+7200<e.q['technical_deadline_unix']
 assert e.q['Main_memory_bytes']==24*G and e.q['Native_memory_bytes']==8*G;e.deadline=min(e.deadline,begun+6600)
 from Scripts.StructTrain.TimeLearner.native_evidence import load
 from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
 from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
 from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
 from Scripts.StructTrain.TimeLearner.job_source_transport import make_envelope,verify_envelope
 from Scripts.StructTrain.TimeLearner import dendr_evaluation as evaluation
 lock=read(e.c/'preTest-lock.json');assert lock['all_Train_and_Cal_closed'] and lock['Test_calls_before_lock']==0 and lock['selection_rule']=='F1_else_F5_else_none'
 own=next(r for r in lock['Test_admissions'] if r['job']==e.j);assert own['source_Cal_job']==e.q['source_Cal_job']
 for entry in lock['closed_sources']:
  for item in entry['metadata_files']:
   p=Path(item['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256']
 for item in lock['closed_source_witnesses']:
  p=Path(item['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256']
 source_root=B/'readbacks'/e.q['source_Cal_job'];cal=read(source_root/'result.json');assert cal['Cal_passed'] and cal['validity']=='valid' and cal['threshold_status']=='confirmed' and cal['Test_used'] is False
 source=Path(cal['selected_model_path']);before=file_record(source);model=load(source);audit_physical_model_data(model,frozen=True)
 assert str(source)==own['source_model_path'] and model['sha256']==own['model_sha256']==cal['selected_model_sha256'] and model['model_revision']==own['model_revision']==cal['selected_model_revision']
 corpus=read(e.c/'corpus.json');cli=inspect_native_cli(e.manifest,['physical-model-evaluate'],require_file_source=True);write(e.o/'cli.json',cli)
 write(e.o/'case-start.json',dict(started_unix=origin,whole_case_deadline_unix=origin+7200,maximum_windows=266,archive_reserve_seconds=600,lock_sha256=hashlib.sha256((e.c/'preTest-lock.json').read_bytes()).hexdigest()))
 results={};paths={}
 for phase in ('Test','Historical','ColdTarget'):
  job=evaluation.make_job(model,corpus,phase,e.j+'/'+phase);assert charged+len(job['trials'])<=266;charged+=len(job['trials'])
  case=e.o/phase;case.mkdir();write(case/'source-model.json',model);transport=make_envelope(job,case/'source-model.json',case);write(case/'job.json',transport);write(case/'source-proof.json',verify_envelope(transport,job,case/'source-model.json',case));write(case/'window-budget.json',dict(reserved_before_launch=charged,maximum_windows=266,partial_attempts_are_not_zero=True))
  e.progress(stage=phase,source_Cal=e.q['source_Cal_job'],reserved_windows=charged);seconds=e.deadline-time.monotonic()-10;assert seconds>=1
  e.execute(e.manifest,['--app-ini',e.manifest['app_ini']['path'],'--timelearner-physical-model-evaluate',str(case/'job.json'),'--timelearner-output',str(case/'native')],case/'process',seconds,cooperative=False)
  result=evaluation.audit_cold_target(case/'native',job,corpus) if phase=='ColdTarget' else evaluation.audit_batch(case/'native',job,corpus,phase)
  write(case/'independent-evaluation.json',result);results[phase]=result;paths[phase]=case/'native';gc.collect()
 replay=evaluation.compare_cold_replay(paths['Test'],paths['ColdTarget']);write(e.o/'cold-replay-comparison.json',replay)
 assert charged==266 and source_closure(e.sdk)==e.before and file_record(source)==before and not e.errors
 result=dict(kind='dendr_timelearner2_short20k_locked_Test_result',schema_version=1,execution='completed',validity='valid',source_Cal_job=e.q['source_Cal_job'],condition_id=cal['condition_id'],variant=cal['variant'],frozen_model_revision=model['model_revision'],threshold=cal['threshold'],physical_windows=charged,Test=results['Test'],Historical=results['Historical'],ColdTarget=results['ColdTarget'],cold_replay=replay,lock_sha256=hashlib.sha256((e.c/'preTest-lock.json').read_bytes()).hexdigest(),threshold_or_variant_changed=False,Train_calls=0,case_started_unix=origin,whole_case_deadline_unix=origin+7200,model_phase_wall_seconds=time.monotonic()-begun,archive_status='pending_bounded_handoff',automatic_retry=False)
 write(e.o/'result.json',result);write(e.o/'terminal.json',dict(execution='completed',validity='valid',source_unchanged=True,case=result));e.progress(stage='closed_locked_Test_pending_archive')
except BaseException as error:
 write(e.o/'failure.json',dict(error=repr(error),traceback=traceback.format_exc(),reserved_physical_windows=charged,actual_physical_windows='derive_from_retained_primary_never_assume_zero',case_started_unix=origin,automatic_retry=False,Train_calls=0));raise
finally:e.close()
