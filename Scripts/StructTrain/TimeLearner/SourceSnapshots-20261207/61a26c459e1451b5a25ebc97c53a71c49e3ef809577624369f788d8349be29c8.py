from pathlib import Path
import json,os,shutil,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'declaration.json').read_bytes());b=Path(d['base']);sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json,applied_loader_environment
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.native_evidence import require
registry=Reservations.open_existing(b/'resource-reservations.sqlite3');lease=None
try:
 native=Path(d['manifest']).parent;old_runtime=json.loads((native/'process/runtime.json').read_bytes());runtime_parent=Path(old_runtime['executable']['path']).parent
 lease=registry.reserve(d['name'],[dict(path=str(p),access=a) for p,a in ((c,'write'),(Path(d['actor']),'read'),(Path(d['matplotlib_libs']),'read'),(native,'read'),(runtime_parent,'read'),(Path(d['output']),'write'))],ttl_seconds=7200,demands=dict(slots=1,memory_bytes=3*1024**3,disk_bytes=d['maximum_output_bytes']))
 runtime=dict(schema_version=2,source_closure=dict(kind='owned_technical_data_report',code_root=d['code_root'],source_manifest_sha256=d['manifest_sha256'],SDK_source_verified=False),executable=file_record(Path(sys.executable)),app_ini=file_record(c/'declaration.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='Full-resolution technical DATA report only; no model execution or new scorer'))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);last=[0.]
 def monitor(state):
  if time.monotonic()-last[0]<1:return
  last[0]=time.monotonic();registry.heartbeat(lease['token'],ttl_seconds=7200);require(shutil.disk_usage(b).free>=d['minimum_free_bytes'],'physical_visual_disk_floor');require(not Path(d['output']).exists() or _allocated_output_bytes(Path(d['output']))<=d['maximum_output_bytes'],'physical_visual_output_budget')
 with applied_loader_environment(runtime):result=execute(runtime,['-B',str(c/'render.py'),str(c)],c,c/'process',d['maximum_wall_seconds'],memory_bytes=d['memory_bytes'],tasks=128,monitor=monitor)
 (c/'process-result.json').write_text(json.dumps(result,indent=2)+'\n');require(result['execution']=='completed' and result['all_processes_closed'],'physical_visual_render_incomplete');require((c/'render-result.json').is_file(),'physical_visual_result_missing')
except BaseException as error:
 (c/'exception.json').write_text(json.dumps(dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None),indent=2)+'\n');raise
finally:
 if lease is not None and (not (c/'process/contained/request.json').exists() or inspect(c/'process/contained')['all_processes_closed']):registry.release(lease['token'],note='Full DATA technical report group closed; scientific verification remains separate')
