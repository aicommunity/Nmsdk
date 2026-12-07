from pathlib import Path
import gc,json,sys,os
c=Path(sys.argv[1]);q=json.loads((c/'queue.json').read_bytes());source=Path(q['source']);b=Path(q['base']);out=Path(q['output']);original=Path(q['request']['path']);native=Path(q['native']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_evidence import load,require
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.linux_count_training import declared_count_job
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
_source_snapshot(source,q['commit']);require(file_record(original)==q['request'],'original_q3_request_changed')
state=inspect(out/'process/contained');require(not state['all_processes_closed']and state['binding']['initial_main_pid']==os.getpid(),'audit_requires_bound_main')
registry=Reservations.open_existing(b/'resource-reservations.sqlite3');lease=registry.reserve(q['job'],[dict(path=str(p),access=a)for p,a in[(source,'read'),(original.parent,'read'),(native,'read'),(Path(q['controller']),'read'),(c,'read'),(out,'write')]],ttl_seconds=7500,demands=dict(slots=1,memory_bytes=24*1024**3,disk_bytes=2*1024**3));write(out/'reservation.json',lease)
request=load(original);require(file_record(Path(request['original_job']['path']))==request['original_job'],'original_resistance_job_changed')
expected=declared_count_job(load(Path(request['original_job']['path'])),request);job=load(native/'train/native/job.json');require(job==expected and job['sha256']=='c990d360d49d8d73fc5fb2f620f750d671d3c305796bc94e4921aae238a56b5c','actual_q3_job_not_declared')
term=load(native/'terminal.json');process=load(native/'train/process/result.json');execution=load(native/'train/native/execution.json')
require(term['execution']=='completed'and term['full_primary_audit_complete']is False and process['execution']=='completed'and process['all_processes_closed']is True and process['runtime_provenance']=='loaded_files_captured','original_q3_not_closed_completed_pending_audit')
require(term['job_sha256']==execution['job_sha256']==job['sha256']and term['native_execution_sha256']==execution['sha256'],'original_q3_execution_binding')
require(type(execution['completed_boundary'])is bool,'original_q3_boundary_type');name='train_learned_state.json'if execution['completed_boundary']else'train_stopped_state.json';require(execution['package_path']==name,'original_q3_package_path');package=native/'train/native'/name;before=file_record(package)
audit=audit_execution('train',native/'train/native',job);require(file_record(package)==before and audit['completed_boundary']==execution['completed_boundary']and audit['training_outcome']==execution['training_outcome'],'q3_primary_audit_binding')
require(audit['evaluation_verdict']is None,'q3_audit_must_not_classify');write(out/'full-primary-audit.json',audit)
summary=native/'train/native'/('train_learned_summary.json'if execution['completed_boundary']else'train_stopped_summary.json');summary_record=file_record(summary);d=load(summary);h=d.get('historical_summary',d);t=d.get('terminal_event',{});candidates=h.get('candidates',[]);counts={str(i):sum(v['input_index']==i for v in candidates)for i in range(4)}
compact=dict(kind='timelearner_actual_q3_closed_training_readback',schema_version=1,job_sha256=job['sha256'],source_summary=summary_record,source_package=before,training_outcome=audit['training_outcome'],completed_boundary=audit['completed_boundary'],terminal={k:t.get(k)for k in('actual_model_epoch','search_terminal_epoch','actual_parameters','search_terminal_parameters','fresh_all_input_verification','status','stopped_outcome','stopped_reason','reason','wall_seconds')},historical={k:h.get(k)for k in('accepted_parameters','actual_parameters','applied_edits','search_probes','composite_counters','final_group_ids','reference_group_ids','outcome','reason','tolerances')},candidate_count=len(candidates),candidate_records_per_input=counts,candidates=[{k:v for k,v in row.items()if v is None or type(v)in(str,int,float,bool)or k in('parameters','full_parameters','capacitance')}for row in candidates],input_traversal=job['configuration']['search']['input_traversal'],classification_performed=False,scientific_verdict=None)
require(file_record(summary)==summary_record,'q3_summary_changed');write(out/'compact-training-readback.json',compact);del d,h,t,candidates,compact;gc.collect()
projection=project_file(package,out/'physical-model-DATA.json',expected_bytes=before['size'],expected_sha256=before['sha256'],maximum_source_bytes=4*1024**3,maximum_output_bytes=128*1024**2);require(projection['model_revision']==audit['training_audit']['model_revision'],'q3_projection_revision_differs_from_full_audit');write(out/'physical-projection.json',projection)
_source_snapshot(source,q['commit']);write(out/'worker-terminal.json',dict(execution='completed',validity='valid',full_primary_audit=file_record(out/'full-primary-audit.json'),compact=file_record(out/'compact-training-readback.json'),physical_projection=projection,original_training_outcome=audit['training_outcome'],completed_boundary=audit['completed_boundary'],native_import_verified=False,calibration_performed=False,classification_performed=False,source_original_unchanged=True,scientific_verdict=None))
