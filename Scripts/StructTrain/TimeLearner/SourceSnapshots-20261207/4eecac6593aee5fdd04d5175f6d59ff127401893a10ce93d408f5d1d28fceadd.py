from pathlib import Path
import sys,json,os,traceback
c=Path(__file__).parent;spec=json.loads((c/'specification.json').read_bytes());source=Path(spec['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_native_job import _run_owned,_identity
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
o=Path(spec['output']);records={p.name:file_record(p)for p in (c/'worker.py',c/'specification.json',c/'supervisor.py')}
def guard():
 assert all(file_record(c/n)==record for n,record in records.items())
(o/'supervisor-identity.json').write_text(json.dumps(_identity(os.getpid()))+'\n')
runtime=dict(schema_version=2,source_closure=dict(kind='stopped_classic_report_controller',tool_root=spec['tool_commit'],request_sha256=records['specification.json']['sha256']),executable=file_record(Path(sys.executable)),app_ini=records['specification.json'],compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='stopped_classic_temporal_report'))
runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);(o/'runtime.json').write_text(json.dumps(runtime,indent=2)+'\n')
try:
 import time
 from Scripts.StructTrain.TimeLearner.contained_process import inspect
 predecessor=Path(spec['base'])/'readbacks/classic-measured-count-closed-primary-verify-elder-z13'
 deadline=time.monotonic()+7200
 while True:
  guard();assert time.monotonic()<deadline,'predecessor_archive_wait_budget'
  assert not(o/'cancel.request').exists(),'queued_report_cancelled'
  terminal=predecessor/'terminal.json'
  if terminal.is_file():
   done=json.loads(terminal.read_bytes());assert done['returncode']==0 and done['collection_result_present']
   assert inspect(predecessor/'process/contained')['all_processes_closed']
   if Reservations.open_existing(Path(spec['base'])/'resource-reservations.sqlite3').inspect()['reserved']['slots']==0:break
  time.sleep(15)
 code=_run_owned(runtime,['-B',str(c/'worker.py')],source,o,o,[],Reservations.open_existing(Path(spec['base'])/'resource-reservations.sqlite3'),spec['job_id'],dict(memory_bytes=2*1024**3,tasks=64,maximum_wall_seconds=3600),dict(minimum_free_bytes=8*1024**3,maximum_increment_bytes=4*1024**3),[o],control_guard=guard)
 (o/'terminal.json').write_text(json.dumps(dict(execution='completed'if code==0 else'process_error',returncode=code,collection_result_present=(o/'collection-result.json').is_file(),scientific_verdict=None))+'\n');sys.exit(code)
except BaseException as error:
 if not isinstance(error,SystemExit):(o/'exception.json').write_text(json.dumps(dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None))+'\n')
 raise
