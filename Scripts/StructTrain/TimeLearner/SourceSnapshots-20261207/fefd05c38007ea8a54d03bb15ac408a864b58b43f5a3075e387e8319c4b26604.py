from pathlib import Path
import json,os,shutil,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'declaration.json').read_bytes());b=Path(d['base']);sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json,applied_loader_environment
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.native_evidence import require
registry=Reservations.open_existing(b/'resource-reservations.sqlite3');lease=None;child=Path(d['output'])/'run/process/contained'
try:
 native=json.loads((c/'runtime.json').read_bytes());sdk=Path(d['sdk_source']);lease=registry.reserve(d['name'],[dict(path=str(p),access=a) for p,a in ((c,'write'),(Path(d['actor']),'read'),(Path(d['inputs']),'read'),(Path(d['source_original']),'read'),(Path(d['source_export']),'read'),(Path(native['executable']['path']).parent,'read'),(sdk,'read'),(Path(d['output']),'write'))],ttl_seconds=10800,demands=dict(slots=1,memory_bytes=5*1024**3,disk_bytes=d['maximum_output_bytes']));runtime=dict(native,executable=file_record(Path(sys.executable)),app_ini=file_record(c/'declaration.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='Finite fixed DATA new-foil study through production pipeline; full observations and negative results retained'));runtime['source_closure']=dict(kind='owned_frozen_protocol_python_controller',root_commit=d['worker_root'],native_runtime_fingerprint=native['runtime_fingerprint'],SDK_source_verified=False);runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);last=[0.]
 def monitor(state):
  if time.monotonic()-last[0]<1:return
  last[0]=time.monotonic();registry.heartbeat(lease['token'],ttl_seconds=10800);require(shutil.disk_usage(b).free>=d['minimum_free_bytes'],'data_replay_disk_floor');require(not Path(d['output']).exists() or _allocated_output_bytes(Path(d['output']))<=d['maximum_output_bytes'],'data_replay_output_budget')
 with applied_loader_environment(runtime):result=execute(runtime,['-B','-m','Scripts.StructTrain.TimeLearner.frozen_physical_foil_study','--controls',str(c)],Path(d['actor']),c/'outer-process',d['maximum_outer_wall_seconds'],memory_bytes=d['outer_memory_bytes'],tasks=128,cooperative_capture=False,monitor=monitor)
 (c/'outer-result.json').write_text(json.dumps(result,indent=2)+'\n')
 require(result['execution']=='completed' and result['all_processes_closed'],'data_replay_controller_incomplete');require((Path(d['output'])/'terminal.json').is_file(),'new_foil_result_missing')
except BaseException as error:
 (c/'supervisor-exception.json').write_text(json.dumps(dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None),indent=2)+'\n');raise
finally:
 closed=True
 if (child/'request.json').exists():
  state=inspect(child)
  if not state['all_processes_closed']:(c/'descendant-after-controller-exit.json').write_text(json.dumps(state,indent=2)+'\n');state=stop(child)
  closed=state['all_processes_closed'];(c/'native-final-closure.json').write_text(json.dumps(state,indent=2)+'\n')
 if lease is not None and closed and (not (c/'outer-process/contained/request.json').exists() or inspect(c/'outer-process/contained')['all_processes_closed']):registry.release(lease['token'],note='Frozen DATA order groups closed; original source outcomes retained')
