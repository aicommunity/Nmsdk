from pathlib import Path
import datetime,json,os,sys,traceback,shutil,ctypes
c=Path(sys.argv[1]);b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'supervisor-owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 assert source_closure(s)['root']['head']=='891a75b39b2b020025aedc7e6158f89fd2f25ed2'and shutil.disk_usage(b).free>8*1024**3
 class Memory(ctypes.Structure):_fields_=[('length',ctypes.c_uint32),('load',ctypes.c_uint32),*[(name,ctypes.c_uint64)for name in ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','extended')]]
 m=Memory();m.length=ctypes.sizeof(m);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));assert m.available_physical>=18*1024**3,'analysis_physical_memory_admission'
 runtime=json.loads((b/'controls/windows-large-Branch-DATA3-local-import-di12/console-runtime.json').read_bytes());runtime['executable']=file_record(Path(sys.executable));runtime['build_flags']=dict(runtime['build_flags'],role='pure_primary_history_audit_and_DATA_projection_no_native_neuron_execution');runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(c/'analysis-runtime.json',runtime)
 with _environment({key:runtime['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  process=execute(runtime,['-B',str(c/'analysis.py'),str(c)],c,c/'process',memory_bytes=16*1024**3,maximum_processes=8,maximum_wall_seconds=7200,lock_file=b/'locks/worker.lock',cooperative_capture=False)
 write(c/'process-result.json',process);assert process['execution']=='completed'and process['returncode']==0 and process['all_processes_closed'],'analysis_process_incomplete'
 result=json.loads((c/'analysis-result.json').read_bytes());write(c/'terminal.json',dict(analysis=result,all_processes_closed=True,analysis_python_runtime_provenance=process['runtime_provenance'],native_neuron_execution_claimed=False,observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_verdict=None))
except BaseException as e:
 write(c/'supervisor-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
