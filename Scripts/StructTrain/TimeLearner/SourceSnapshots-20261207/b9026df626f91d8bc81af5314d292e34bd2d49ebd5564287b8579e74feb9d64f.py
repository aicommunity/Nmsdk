from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import _artifact_records
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();native=b/'jobs/classic-policy4-data3-midgap-eight-dk10/native';out=native.parent;assert load(out/'terminal.json')['complete_observations']==8 and all(not live(api,k,load(p))for p in out.rglob('owned-process.json'))
before=file_record(native/'execution.json');execution=load(native/'execution.json');_artifact_records(native,execution);audit=load(out/'audit.json');assert audit['frozen_model_verified']and audit['metrics']['validity']=='valid'
spec,observations=load_physical_model_data_evaluation(native/'evaluation.json');result=summarize_trial_timing(spec,observations,audit['metrics']);_artifact_records(native,execution);assert file_record(native/'execution.json')==before
c=b/'controls/classic-policy4-eight-event-timing-dk22';assert not c.exists();c.mkdir();record=dict(kind='timelearner_Classic_policy4_audited_actual_event_timing',schema_version=1,observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_execution=before,source_audit=file_record(out/'audit.json'),summary=result,all_primary_bytes_rechecked=True,native_processes_closed=True,source_training_outcome='budget_exhausted',original_counts_unchanged=True,scientific_verdict=None)
(c/'timing.json').write_bytes((json.dumps(record,indent=2)+'\n').encode());print(json.dumps(record))
