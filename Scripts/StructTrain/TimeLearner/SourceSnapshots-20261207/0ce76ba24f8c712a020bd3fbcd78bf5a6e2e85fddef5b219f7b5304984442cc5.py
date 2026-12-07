from pathlib import Path
import sys,os,json,traceback,datetime,hashlib
b=Path('C:/Projects/TimeLearnerWorker');c=b/'artifact-controls/original-Branch-g2-full-primary-df8';actor=b/'source-measured-count-native-win-a3';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
import ctypes as C
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
import Scripts.StructTrain.TimeLearner.windows_process as backend
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[C.c_ulong,C.c_int,C.c_ulong];k.OpenProcess.restype=C.c_void_p;k.CloseHandle.argtypes=[C.c_void_p]
 handle=k.OpenProcess(0x1000,False,os.getpid());assert handle
 try:owner=dict(pid=os.getpid(),**api.identity(handle))
 finally:k.CloseHandle(handle)
 write(c/'supervisor-owner.json',owner);request=json.loads((c/'request.json').read_bytes())
 assert file_record(c/'archive.py')['sha256']==request['worker_sha256']
 exe=Path(sys.executable).with_name('python.exe');assert exe.is_file()
 manifest=dict(schema_version=2,windows_source_root=str(actor),source_closure=source_closure(actor),executable=file_record(exe),app_ini=file_record(c/'request.json'),compiler=file_record(exe),resolved_libraries=[],loaded_process_files=None,windows_backend=file_record(Path(backend.__file__)),build_flags=dict(role='Python streaming archive of an already closed experiment; no models or builds',worker_sha256=request['worker_sha256']),loader_environment={key:os.environ.get(key)for key in('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')})
 manifest['build_flags']['windows_backend_sha256']=manifest['windows_backend']['sha256'];manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);write(c/'archive-runtime.json',manifest)
 result=execute(manifest,['-B','-X','utf8',str(c/'archive.py'),str(c)],b,c/'archive-process',memory_bytes=3*1024**3,maximum_processes=4,maximum_wall_seconds=7200,lock_file=b/'locks/artifact-archive.lock')
 write(c/'process-result.json',result)
 assert result['execution']=='completed'and result['all_processes_closed']and result['validity']=='valid'
 terminal=json.loads((c/'terminal.json').read_bytes());assert terminal['execution']=='completed'and terminal['native_files']==4791
 write(c/'supervisor-terminal.json',dict(execution='completed',all_processes_closed=True,native_files=4791,archive=terminal['archive'],bundle=terminal['bundle'],original_sources_not_deleted=True,M40_publication_pending=True,independent_restore_pending=True,numerical_models_executed=False,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(c/'supervisor-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),original_sources_not_deleted=True));raise
