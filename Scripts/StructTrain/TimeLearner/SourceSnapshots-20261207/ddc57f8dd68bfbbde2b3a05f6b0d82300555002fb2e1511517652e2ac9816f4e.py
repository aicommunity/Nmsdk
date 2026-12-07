from pathlib import Path
import json,sys,traceback
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
from Scripts.StructTrain.TimeLearner.native_evidence import require
try:
 require(file_record(c/'worker.py')['sha256']==d['worker_sha256'],'validation_worker_changed');runtime=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py');runtime.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'specification.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(runtime['build_flags'],role='Actual Windows process/Console CLI regressions; no model training',windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']));runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);(c/'runtime.json').write_text(json.dumps(runtime,indent=2)+'\n')
 with _environment({k:runtime['loader_environment'].get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):result=execute(runtime,['-B',str(c/'worker.py'),str(c)],c,c/'process',memory_bytes=2*1024**3,maximum_processes=64,maximum_wall_seconds=1800,lock_file=c/'validation.lock',cooperative_capture=False)
 (c/'process-result.json').write_text(json.dumps(result,indent=2)+'\n');require(result['execution']=='completed' and result['all_processes_closed'],'actual_windows_validation_incomplete');record=json.loads((Path(d['output'])/'test-result.json').read_bytes());require(record['assertions_passed'] and record['executed']==d['expected_tests'],'actual_windows_validation_failed');(c/'terminal.json').write_text(json.dumps(dict(actual_windows_checks_passed=True,executed=record['executed'],source_root=d['source_root'],all_processes_closed=True,scientific_verdict=None),indent=2)+'\n')
except BaseException as e:
 (c/'exception.json').write_text(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None),indent=2)+'\n');raise
