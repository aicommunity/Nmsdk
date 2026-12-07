from pathlib import Path
import ctypes as C,json,os,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-delay-connected-fixture-native-win-ax3';op=b/'archive-transfers/Delay-complete-proof-ax47';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
import Scripts.StructTrain.TimeLearner.windows_process as backend
def write(n,v):(op/n).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
try:
 api=_Windows();kernel=C.WinDLL('kernel32');kernel.GetCurrentProcess.restype=C.c_void_p;write('owner.json',dict(pid=os.getpid(),**api.identity(kernel.GetCurrentProcess())))
 manifest=dict(schema_version=2,windows_source_root=str(source),source_closure=source_closure(source),executable=file_record(Path(sys.executable)),app_ini=file_record(op/'operation.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=file_record(Path(backend.__file__)),build_flags=dict(role='archive_closed_native_primary;no_new_models',windows_backend_sha256=file_record(Path(backend.__file__))['sha256']),loader_environment={key:os.environ.get(key)for key in('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')})
 manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);write('runtime.json',manifest)
 result=execute(manifest,['-B','-X','utf8',str(op/'archive-worker.py')],op,op/'process',memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800,lock_file=b/'locks/worker.lock');write('process-result.json',result)
 assert result['execution']=='completed'and result['all_processes_closed']and result['returncode']==0
 write('terminal.json',dict(execution='completed',archive=json.loads((op/'archive-result.json').read_bytes()),native_tests_not_repeated=True,scientific_verdict=None))
except BaseException as e:write('exception.json',dict(reason=str(e),traceback=traceback.format_exc()));raise
