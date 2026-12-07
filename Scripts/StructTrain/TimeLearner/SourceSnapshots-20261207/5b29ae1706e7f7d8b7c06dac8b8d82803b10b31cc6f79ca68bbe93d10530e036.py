from pathlib import Path
import os,sys,json,subprocess,hashlib,traceback,ctypes as C,unittest,io
from ctypes import wintypes as W
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8')
base=Path('C:/Projects/TimeLearnerWorker');provider=base/'source-windows-module-diagnostics-a1';source=base/'source-4b4f32262-a4'
build=base/'build-a4';runtime=base/'runtime-windows-assigned-sdk-a1';old_runtime=base/'runtime-a6';prior=base/'jobs/windows-assigned-sdk-a1'
out=base/'jobs/windows-module-diagnostics-a1';out.mkdir(exist_ok=False)
def write(n,v):(out/n).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory(folder):return {str(p.relative_to(folder)):{'bytes':p.stat().st_size,'sha256':digest(p)} for p in folder.rglob('*') if p.is_file()}
(out/'producer.txt').write_bytes(Path(__file__).read_bytes());passed=False;gates=[]
try:
 sys.path.insert(0,str(provider))
 from Scripts.StructTrain.TimeLearner.windows_process import _Windows
 from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
 previous=json.loads((prior/'build-result.json').read_text());assert previous['returncode']==0 and previous['execution']=='descendants_remaining' and previous['all_processes_closed'] is True
 assert json.loads((prior/'terminal.json').read_text())['passed'] is False
 api=_Windows();k=C.WinDLL('kernel32',use_last_error=True);op=k.OpenJobObjectW;op.argtypes=(W.DWORD,W.BOOL,W.LPCWSTR);op.restype=W.HANDLE
 handle=op(4,False,previous['job_name'])
 if handle:
  try:assert api.pids(handle)==[]
  finally:api.close(handle)
  closed='empty'
 else:assert C.get_last_error()==2;closed='absent'
 write('prior-build-closure.json',{'job_name':previous['job_name'],'kernel_state':closed,'compilation_exit_zero':True,'build_execution_accepted':False,'remaining_pid_identity_unknown':previous['descendants_at_main_exit']})
 closure=source_closure(source);assert closure['root']['head']=='8314e98f7dbd93441d81de32e7c7174f0fafac24' and closure==json.loads((prior/'source-closure.json').read_text());write('source-closure.json',closure)
 assert subprocess.check_output(['git','-C',str(provider),'rev-parse','HEAD']).decode().strip()=='7351ad853e924efd6ef0ba576075737e798e0e11'
 old=inventory(old_runtime);assert old==json.loads((prior/'previous-runtime-before.json').read_text());write('previous-runtime-before.json',old)
 frozen=inventory(runtime);write('runtime-before.json',frozen)
 cache=(build/'CMakeCache.txt').read_text();compiler=next(line.split('=',1)[1] for line in cache.splitlines() if line.startswith('CMAKE_CXX_COMPILER:'))
 backend=file_record(provider/'Scripts/StructTrain/TimeLearner/windows_process.py')
 def manifest(executable,ini,role):
  value={'schema_version':2,'windows_source_root':str(source),'source_closure':source_closure(source),
   'executable':file_record(executable),'app_ini':file_record(ini),'compiler':file_record(Path(compiler)),
   'resolved_libraries':[file_record(p) for p in runtime.glob('*.dll')] if runtime.exists() else [],
   'loaded_process_files':None,'windows_backend':backend,'build_flags':{'role':role,'windows_backend_sha256':backend['sha256'],'parallelism':1,'ASan':False},
   'loader_environment':{key:os.environ.get(key) for key in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}}
  value['runtime_identity']=runtime_content_identity(value);value['runtime_fingerprint']=digest_json(value['runtime_identity']);return value
 os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['TIMELEARNER_OBSERVATION_TEST_DIR']=str(out/'observation-fixture');os.environ['TIMELEARNER_PROFILE_TEST_DIR']=str(out/'profile-fixture')
 os.environ['TIMELEARNER_WINDOWS_SDK_SOURCE']=str(source);os.environ['TIMELEARNER_WINDOWS_PROCESS_OUTPUT']=str(out/'backend-controls')
 stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_windows_process')
 controls=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);(out/'backend-controls.log').write_text(stream.getvalue(),encoding='utf-8')
 write('backend-controls.json',{'passed':controls.wasSuccessful(),'tests_run':controls.testsRun,'skipped':len(controls.skipped)})
 assert controls.wasSuccessful() and controls.testsRun==16 and not controls.skipped

 for name,exe,ids,wall in [('short-native','Test_PulseLib_StorageComponents.exe',['NativeBurstAssignment/BranchWrongPhysicalSelector'],180)]:
  value=manifest(runtime/exe,runtime/'NeuroModelerConsole.ini','windows_native_regression');write(name+'-runtime.json',value)
  definition={'kind':'timelearner_native_test_gate','schema_version':4,'runtime_manifest':str(out/(name+'-runtime.json')),'source_root':str(source),'expected_test_ids':ids,'maximum_wall_seconds':wall,'asan_options':'','cooperative_runtime_capture':True,'process_limits':{'memory_bytes':3*1024**3,'maximum_processes':1},'worker_lock':str(base/'locks/worker.lock')}
  write(name+'-spec.json',definition);gate=run_native_gate(out/(name+'-spec.json'),out/name);gates.append(gate);write('gates.json',gates)
  assert gate['validity']=='valid' and gate['assertion_status']=='passed'
 after_runtime=inventory(runtime);write('runtime-after.json',after_runtime)
 stable=lambda records:{key:value for key,value in records.items() if not key.replace('\\','/').startswith('EventsLog/')}
 assert stable(after_runtime)==stable(frozen),'runtime_binary_or_configuration_changed'
 after=inventory(old_runtime);write('previous-runtime-after.json',after);assert after==old and source_closure(source)==closure
 write('CMakeCache.txt.json',{'content':(build/'CMakeCache.txt').read_text()})
 passed=True
except BaseException as error:write('exception.json',{'reason':str(error),'traceback':traceback.format_exc()})
finally:
 write('runtime-final.json',inventory(runtime))
 for log in (runtime/'EventsLog').rglob('*'):
  if log.is_file():
   destination=out/'runtime-event-logs'/log.relative_to(runtime/'EventsLog');destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(log.read_bytes())
 write('terminal.json',{'build_execution_accepted':False,'compiled_runtime_tested':True,'gates_passed':len([g for g in gates if g['validity']=='valid' and g['assertion_status']=='passed']),'passed':passed,'scientific_worker_admitted':False,'classification_evaluated':False,'whole_plan_complete':False})
 print('FINISHED',passed,flush=True)
raise SystemExit(0 if passed else 1)
