from pathlib import Path
import gc,json,os,sys
c=Path(sys.argv[1]);s=json.loads((c/'specification.json').read_bytes());source=Path(s['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
out=Path(s['output']);native=Path(s['native']);audit=Path(s['audit']);owner=inspect(out/'process/contained')
assert not owner['all_processes_closed'] and owner['binding']['initial_main_pid']==os.getpid()
_source_snapshot(source,s['source_commit'])
registry=Reservations.open_existing(Path(s['base'])/'resource-reservations.sqlite3')
lease=registry.reserve(s['job'],[dict(path=str(source),access='read'),dict(path=str(c),access='read'),dict(path=str(native),access='read'),dict(path=str(audit),access='read'),dict(path=str(out),access='write')],ttl_seconds=3900,demands=dict(slots=1,memory_bytes=24*1024**3,disk_bytes=1024**3))
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(out/'reservation.json',lease)
validation=json.loads((audit/'worker/validation/result.json').read_bytes());assert validation['assertion_status']=='passed' and validation['executed_tests']==1 and not validation['failures'] and not validation['errors'] and not validation['skipped']
proof_path=audit/'worker/tmp/matched-count-training-audit.json';proof=json.loads(proof_path.read_bytes());a=proof['full_primary_audit'];assert a['training_outcome']=='budget_exhausted' and a['completed_boundary'] is False and proof['source_package_full_decodes']==1
write(out/'full-primary-audit.json',a['training_audit']);write(out/'source-proof-binding.json',dict(proof=file_record(proof_path),validation=file_record(audit/'worker/validation/result.json'),source_package=proof['source_package'],training_outcome='budget_exhausted',completed_boundary=False))
p=native/'train_stopped_summary.json';before=file_record(p);d=json.loads(p.read_bytes());h=d['historical_summary'];t=d['terminal_event']
result=dict(kind='timelearner_actual_policy0_training_compact_readback',schema_version=1,source_summary=before,source_proof=file_record(proof_path),outer_parameters=d['parameters'],terminal={k:t[k] for k in ('actual_model_epoch','search_terminal_epoch','actual_parameters','search_terminal_parameters','fresh_all_input_verification','status','stopped_outcome','stopped_reason','reason','wall_seconds')},historical={k:h[k] for k in ('accepted_parameters','actual_parameters','applied_edits','search_probes','composite_counters','final_group_ids','reference_group_ids','outcome','reason','tolerances')},candidate_count=len(h['candidates']),candidates=[],training_completed=False,classification_performed=False,scientific_verdict=None)
for v in h['candidates']:
 row={k:x for k,x in v.items() if x is None or type(x) in (str,int,float,bool) or k in ('parameters','full_parameters','capacitance')};result['candidates'].append(row)
assert file_record(p)==before
write(out/'compact-training-readback.json',result)
del d,h,t,result;gc.collect()
package=native/'train_stopped_state.json';record=proof['source_package'];assert record['path']==str(package) and record['sha256']=='7edc3b311f8c97cf444587e32d0a0e91f2c5d24592308bfc396e80cadd8b121e' and record['size']==881326992
projection=project_file(package,out/'physical-model-DATA.json',expected_bytes=record['size'],expected_sha256=record['sha256'])
assert projection['model_revision']==a['training_audit']['model_revision']
write(out/'physical-projection.json',projection);_source_snapshot(source,s['source_commit'])
write(out/'analysis-result.json',dict(execution='completed',original_training_outcome='budget_exhausted',compact=file_record(out/'compact-training-readback.json'),physical_projection=projection,source_primary_audit=file_record(proof_path),native_import_verified=False,classification_performed=False,scientific_verdict=None))
