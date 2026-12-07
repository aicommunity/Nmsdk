from pathlib import Path
import ctypes as C,datetime,json,os,shutil,sys,time,traceback
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());b=Path('C:/Projects/TimeLearnerWorker');actor=Path(q['actor']);sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.prepared_physical_repeat import prepare,run
from Scripts.StructTrain.TimeLearner.prepared_physical_study import _source
api,k=_kernel();begin=time.monotonic()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));records={n:file_record(c/n)for n in ['worker.py','request.json']}
def guard():
 assert time.monotonic()-begin<q['maximum_whole_seconds'],'native_repeat_whole_budget'
 for n,v in records.items():assert file_record(c/n)==v
 for n in ['predecessor_request','accepted_tests','accepted_tests_terminal']:assert file_record(Path(q[n]['path']))==q[n]
try:
 _source_snapshot(actor,q['actor_commit']);previous=Path(q['predecessor']);start=time.monotonic()
 while True:
  guard();assert load(previous/'owner.json')==q['predecessor_owner'];alive=live(api,k,q['predecessor_owner'])
  if(previous/'exception.json').is_file():raise RuntimeError('source_recognition_sequence_failed_no_repeat')
  if(previous/'terminal.json').is_file()and not alive:break
  assert time.monotonic()-start<q['maximum_wait_seconds'],'native_repeat_predecessor_wait_budget';p=c/'waiting.pending';p.write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_owner_live=alive,exact_predecessor=q['predecessor_owner'],native_repeat_started=False))+'\n');os.replace(p,c/'waiting.json');time.sleep(30)
 terminal=load(previous/'terminal.json');source_outcome=terminal['source_original_training_outcome'];source_boundary=terminal['source_completed_boundary'];request=load(Path(q['predecessor_request']['path']));negative=terminal.get('native_candidate_or_classification_not_run')is True
 source_name=request['baseline_job']if negative else request['confirmation_job'];source=b/'controls'/source_name
 memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)));assert memory.available_physical>=10*1024**3 and shutil.disk_usage(b).free>=3*1024**3,'native_repeat_capacity'
 declaration=dict(kind='timelearner_physical_repeat_preparation',schema_version=1,source_controls=str(source),run_id=q['run_id'],python_source=q['actor'],python_root=q['actor_commit']);write(c/'repeat-declaration.json',declaration);prepared=prepare(declaration);write(c/'repeat-starting.json',dict(controls=str(prepared),original_calibration_had_no_candidate=negative,source_training_outcome=source_outcome,source_completed_boundary=source_boundary,new_Train=False,threshold_selected=False,scientific_verdict=None));result=run(prepared);verified=_source(prepared);assert result['all_eight_waveforms_and_events_preserved']and verified['model']['model_revision']==result['model_revision']and verified['metrics']['pooled_counts']==result['counts'];guard();_source_snapshot(actor,q['actor_commit'])
 write(c/'terminal.json',dict(kind='timelearner_Classic_cap24_full_native_repeat_and_study_admission',schema_version=1,execution='completed',validity='valid',actual_repeat=result,repeat_terminal=file_record(b/'jobs'/q['run_id']/'repeat-terminal.json'),frozen_study_adapter_admitted=True,all_eight_actual_responses_compared=True,source_original_training_outcome=source_outcome,source_completed_boundary=source_boundary,source_no_threshold_candidate=negative,new_Train=False,new_threshold_selected=False,full_primary_archival_pending=True,scientific_verdict=None))
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),no_automatic_native_retry=True,no_new_Train=True,scientific_verdict=None));raise
