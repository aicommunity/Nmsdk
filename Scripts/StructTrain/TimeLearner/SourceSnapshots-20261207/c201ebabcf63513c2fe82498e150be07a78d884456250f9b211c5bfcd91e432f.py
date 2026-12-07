from pathlib import Path
import json,os,sys,traceback
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());actor=Path(d['actor']);out=Path(d['output']);b=Path(d['base'])
sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity,_run_owned
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
def write(p,v):
 with Path(p).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def guard():
 _source_snapshot(actor,d['source_root']);assert file_record(c/'worker.py')['sha256']==d['worker_sha256'];assert all(file_record(Path(r['path']))==r for r in d['bound_inputs'])
try:
 write(out/'owner.json',_identity(os.getpid()));guard();registry=Reservations.open_existing(b/'resource-reservations.sqlite3')
 runtime=dict(schema_version=2,source_closure=dict(kind='closed_observation_audit_without_process_reclassification',tool_root=d['source_root'],worker_sha256=d['worker_sha256']),
  executable=file_record(Path(sys.executable)),app_ini=file_record(c/'specification.json'),compiler=file_record(Path(sys.executable)),
  resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='full evidence analysis no model execution'))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'runtime.json',runtime)
 result=_run_owned(runtime,['-B',str(c/'worker.py'),str(c)],actor,out,out,[],registry,d['job'],
  dict(memory_bytes=16*1024**3,tasks=128,maximum_wall_seconds=3600),
  dict(minimum_free_bytes=8*1024**3,maximum_increment_bytes=256*1024**2),[out,c],control_guard=guard)
 assert result==0 and json.loads((out/'worker-terminal.json').read_bytes())['completed'],'observation_audit_failed'
 write(out/'terminal.json',dict(execution='completed',observation_audit_passed=True,
  original_execution='process_error',original_execution_reclassified=False,audit=file_record(out/'observation-audit.json'),scientific_verdict=None))
except BaseException as e:
 write(out/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),original_execution_reclassified=False,scientific_verdict=None));raise
