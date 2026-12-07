from pathlib import Path
import ctypes as C,json,os,sys,traceback
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
from Scripts.StructTrain.TimeLearner.native_gate import _environment
def write(n,v):(c/n).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
try:
 api=_Windows();k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;write('owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)));assert memory.available_physical>4*1024**3,'collection_auxiliary_memory_admission'
 assert file_record(c/'worker.py')['sha256']==d['worker_sha256'] and file_record(Path(d['audit_record']['path']))==d['audit_record']
 r=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py');r.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'specification.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(r['build_flags'],role='Stream immutable completed N0 primary bytes at low priority; no new model execution',windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']))
 r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);write('runtime.json',r)
 with _environment({key:r['loader_environment'].get(key) for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(r,['-B','-X','utf8',str(c/'worker.py'),str(c)],c,c/'process',memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=3600,lock_file=c/'collection.lock',cooperative_capture=False)
 write('process-result.json',result);assert result['execution']=='completed' and result['all_processes_closed'],'complete_primary_collection_failed'
 write('terminal.json',dict(execution='completed',validity='valid',primary_collection_complete=True,all_processes_closed=True,output=d['output'],central_archive_transfer_pending=True,source_files_not_removed=True,scientific_verdict=None))
except BaseException as e:write('exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
