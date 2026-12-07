from pathlib import Path
import ctypes as C,json,os,shutil,sys,traceback
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());sys.path.insert(0,q['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import _Windows,execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
def write(n,v):(c/n).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
try:
 api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;write('owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)));assert memory.available_physical>=6*1024**3 and shutil.disk_usage(c).free>=3*1024**3
 assert file_record(c/'worker.py')['sha256']==q['worker_sha256'];r=json.loads(Path(q['runtime']).read_bytes());backend=file_record(Path(q['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py');r.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'request.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(r['build_flags'],role='Actual-source physical-repeat metadata preparation tests; no native model calculation',python_source_root=q['python_root'],windows_backend_sha256=backend['sha256']));r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);write('runtime.json',r)
 with _environment({key:r['loader_environment'].get(key)for key in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}):
  p=execute(r,['-B','-X','utf8',str(c/'worker.py'),str(c)],q['actor'],c/'process',memory_bytes=4*1024**3,maximum_processes=64,maximum_wall_seconds=1800,lock_file=c/'metadata-tests.lock',cooperative_capture=False)
 write('process-result.json',p);assert p['execution']=='completed'and p['returncode']==0 and p['all_processes_closed'];tests=json.loads((c/'test-result.json').read_bytes());assert tests['successful']and tests['testsRun']==6 and not tests['skipped'];write('terminal.json',dict(execution='completed',validity='valid',testsRun=6,actual_source_fixture_verified=True,metadata_only=True,full_native_repeat_not_yet_accepted=True,all_processes_closed=True,scientific_verdict=None))
except BaseException as e:write('exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
