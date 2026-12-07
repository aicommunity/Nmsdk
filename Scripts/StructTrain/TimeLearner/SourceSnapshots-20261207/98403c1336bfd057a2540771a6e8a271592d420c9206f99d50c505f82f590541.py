from pathlib import Path
import json,sys,traceback
c=Path(sys.argv[1]);s=json.loads((c/'specification.json').read_bytes());source=Path(s['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_native_job import _run_owned,_identity
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
out=Path(s['output'])
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',_identity())
try:
 _source_snapshot(source,s['source_commit']);controls={n:file_record(c/n) for n in ('worker.py','supervisor.py','specification.json')}
 def guard():
  for n,v in controls.items():assert file_record(c/n)==v,'analysis_control_changed'
 runtime=dict(schema_version=2,source_closure=dict(kind='closed_primary_summary_DATA_projection',tool_root=s['source_commit'],controls=s['job']),executable=file_record(Path(sys.executable)),app_ini=controls['specification.json'],compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='read_only_original_primary_with_new_DATA_projection'))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'runtime.json',runtime)
 result=_run_owned(runtime,['-B',str(c/'worker.py'),str(c)],source,out,out,[],Reservations.open_existing(Path(s['base'])/'resource-reservations.sqlite3'),s['job'],dict(memory_bytes=4*1024**3,tasks=64,maximum_wall_seconds=7200),dict(minimum_free_bytes=4*1024**3,maximum_increment_bytes=3*1024**3),[out],control_guard=guard)
 write(c/'terminal.json',dict(returncode=result,analysis=json.loads((out/'analysis-result.json').read_bytes()) if (out/'analysis-result.json').exists() else None,no_native_Train_started=True,scientific_verdict=None));assert result==0
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),no_native_restart=True));raise
