from pathlib import Path
import hashlib,json,os,sys,traceback
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
try:
 assert file_record(c/'worker.py')['sha256']==d['worker_sha256']
 runtime=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py')
 runtime.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'specification.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(runtime['build_flags'],role='Low priority production DATA preparer regression against an actual completed replay; no model execution',windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);(c/'runtime.json').write_text(json.dumps(runtime,indent=2)+'\n')
 with _environment({k:runtime['loader_environment'].get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(runtime,['-B',str(c/'worker.py'),str(c)],c,c/'process',memory_bytes=4*1024**3,maximum_processes=16,maximum_wall_seconds=900,lock_file=c/'validation.lock',cooperative_capture=False)
 (c/'process-result.json').write_text(json.dumps(result,indent=2)+'\n')
 record=json.loads((Path(d['output'])/'validation/result.json').read_bytes())
 terminal=dict(passed=result['execution']=='completed' and result['all_processes_closed'] and record['assertion_status']=='passed',process=result,validation=record,source_root=d['source_root'],native_model_executed=False,concurrent_training_not_restarted=True,scientific_verdict=None)
 (c/'terminal.json').write_text(json.dumps(terminal,indent=2)+'\n')
 if not terminal['passed']:raise RuntimeError('frozen_study_preparation_validation_failed')
except BaseException as error:
 (c/'exception.json').write_text(json.dumps(dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None),indent=2)+'\n');raise
