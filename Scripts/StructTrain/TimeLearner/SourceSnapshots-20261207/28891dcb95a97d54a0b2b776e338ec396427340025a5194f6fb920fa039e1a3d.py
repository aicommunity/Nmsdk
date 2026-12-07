from pathlib import Path
import json,sys,traceback
c=Path(sys.argv[1]);job_control=Path(sys.argv[2]);source=Path('C:/Projects/TimeLearnerWorker/source-candidate-cap-tools-win-dp6');sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.runtime import file_record
try:
 spec=load(job_control/'specification.json');out=Path(spec['output']);process=load(out/'train/process-result.json');assert process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
 job=load(job_control/'job.json');native=out/'train/native';before=file_record(native/'execution.json');result=audit_execution('train',native,job);assert before==file_record(native/'execution.json')
 proof=dict(kind='timelearner_Classic_candidate_cap_full_primary_audit',schema_version=1,job_sha256=job['sha256'],source_execution=before,full_primary_audit=result,training_outcome=result.get('training_outcome'),completed_boundary=result.get('completed_boundary'),original_outcome_unchanged=True,process_closed=True,native_execution_attested_by_portable_reader=False,scientific_verdict=None)
 with(job_control/'full-primary-audit.json').open('x',encoding='utf-8',newline='\n')as f:json.dump(proof,f,indent=2,allow_nan=False);f.write('\n')
 print(json.dumps(dict(training_outcome=proof['training_outcome'],completed_boundary=proof['completed_boundary'],full_primary_audit_complete=True)))
except BaseException as e:
 with(job_control/'full-primary-audit-exception.json').open('x',encoding='utf-8',newline='\n')as f:json.dump(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None),f,indent=2);f.write('\n')
 raise
