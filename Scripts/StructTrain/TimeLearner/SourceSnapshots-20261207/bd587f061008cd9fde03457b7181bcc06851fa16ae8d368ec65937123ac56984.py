from pathlib import Path
import importlib.util,json,os,sys
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());actor=Path(d['actor']);out=Path(d['output']);source=Path(d['source_controls']);old=Path(d['source_output']);b=Path(d['base'])
sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.native_evidence import require
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.stopped_evidence import load_case
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
registry=Reservations.open_existing(b/'resource-reservations.sqlite3');demands=dict(slots=1,memory_bytes=16*1024**3,disk_bytes=256*1024**2)
if registry.managed_units:demands['tasks']=128
lease=registry.reserve(d['job'],[dict(path=str(p),access=a) for p,a in ((actor,'read'),(source,'read'),(old,'read'),(c,'read'),(out,'write'))],
 ttl_seconds=3900,demands=demands,controller_directory=out/'process/contained' if registry.managed_units else None)
write(out/'reservation.json',lease)
assert inspect(old/'process/contained')['all_processes_closed']
original_process=read(old/'process-result.json');assert original_process['execution']=='process_error' and original_process['returncode']==2 and original_process['all_processes_closed']
assert original_process['runtime_provenance']=='loaded_files_captured' and (old/'process/stderr.log').read_text().strip()=='native_runtime_capture_not_acknowledged'
ready=read(old/'process/capture-ready.json');ack=read(old/'process/capture-ack.json')
assert ack==dict(ready,kind='native_runtime_capture_ack')
assert (old/'process/capture-ack.json').stat().st_mtime_ns-(old/'process/capture-ready.json').stat().st_mtime_ns>10_000_000_000
spec=read(source/'specification.json');path=source/'worker.py';assert file_record(path)['sha256']==spec['worker_sha256']
module_spec=importlib.util.spec_from_file_location('original_prepared_diagnostic_inventory',path);original=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(original)
inputs=Path(spec['inputs']);assert original.inventory(inputs,file_record)==spec['input_inventory']
envelope=read(inputs/'native-job-source.json');assert envelope['sha256']==sha({k:v for k,v in envelope.items() if k!='sha256'})
assert envelope['source']['field']=='source_stopped' and envelope['source']['path'] in spec['input_inventory']
source_case=load_case(inputs/envelope['source']['path']);assert source_case[0]['sha256']==envelope['source']['package_sha256']==spec['source_package_sha256']
assert source_case[0]['model_revision']==spec['source_model_revision']
job=dict(envelope['job'],source_stopped=source_case[0]);assert job['sha256']==spec['resolved_job_sha256']==sha({k:v for k,v in job.items() if k!='sha256'})
audited=audit_execution('diagnostic-evaluate',old/'native',job,source_case)
assert audited['diagnostic_only'] and audited['frozen_model_verified'] and audited['metrics']['validity']=='valid' and len(audited['metrics']['trials'])==8
assert original.inventory(inputs,file_record)==spec['input_inventory']
assert all(file_record(Path(r['path']))==r for r in d['bound_inputs'])
write(out/'observation-audit.json',dict(kind='timelearner_closed_diagnostic_observation_audit',schema_version=1,
 original_execution_axis='process_error',original_process=original_process,original_process_record=file_record(old/'process-result.json'),
 observed_validity_axis='valid',original_execution_reclassified=False,original_pipeline_result_still_rejected=True,
 original_training_outcome='budget_exhausted',training_completed=False,native_evidence=audited,
 complete_source_history_audited=True,all_input_bytes_unchanged=True,ack_identity_valid_but_late=True,
 original_threshold_result_not_replaced=True,scientific_verdict=None))
write(out/'worker-terminal.json',dict(completed=True,complete_observations_audited=True,original_execution_reclassified=False,scientific_verdict=None))
