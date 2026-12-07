from pathlib import Path
import json,sys,traceback
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
try:
 assert file_record(c/'worker.py')['sha256']==d['worker_sha256'];r=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py');r.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'specification.json'),compiler=file_record(Path(d['toolchain']['CMAKE_CXX_COMPILER'])),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(r['build_flags'],role='Low priority isolated production controller build and all decision tests; no scientific model execution',windows_backend_sha256=backend['sha256'],decision_root=d['root'],decision_pulse=d['pulse']))
 r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);(c/'runtime.json').write_text(json.dumps(r,indent=2)+'\n')
 with _environment({k:r['loader_environment'].get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):result=execute(r,['-B','-X','utf8',str(c/'worker.py'),str(c)],c,c/'process',memory_bytes=4*1024**3,maximum_processes=64,maximum_wall_seconds=3600,lock_file=c/'isolated-decision-build.lock',cooperative_capture=False)
 (c/'process-result.json').write_text(json.dumps(result,indent=2)+'\n');assert result['returncode']==0 and result['all_processes_closed'] and result['execution'] in ('completed','descendants_remaining'),'bounded_decision_build_or_test_failed'
 record=json.loads((Path(d['output'])/'decision-result.json').read_bytes());(c/'terminal.json').write_text(json.dumps(dict(passed=True,process=result,decision=record,compiler_descendants_reaped_after_completed_test=bool(result['descendants_at_main_exit']),raw_kernel_execution_preserved=True,original_native_sources_and_runtimes_unchanged=True,scientific_verdict=None),indent=2)+'\n')
except BaseException as e:(c/'exception.json').write_text(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None),indent=2)+'\n');raise
