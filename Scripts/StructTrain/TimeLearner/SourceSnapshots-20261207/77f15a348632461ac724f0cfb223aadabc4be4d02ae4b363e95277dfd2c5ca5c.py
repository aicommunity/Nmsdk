from pathlib import Path
import os,sys,json,hashlib,subprocess,ctypes,traceback,unittest,io
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8');os.environ['GIT_NO_LAZY_FETCH']='1'
BASE=Path('C:/Projects/TimeLearnerWorker');TOOLS=BASE/'source-windows-job-drain-034-api-a1';SDK=BASE/'source-fixture-identity-windows-a2';BUILD=BASE/'build-fixture-identity-windows-a2';OUT=BASE/'jobs/windows-job-drain-api-a2'
assert sys.argv[1:]==['--execute-reviewed-api-gate'];OUT.mkdir(exist_ok=False);sys.path.insert(0,str(TOOLS))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.validation import preflight,package_fingerprint
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
def record(p):return {'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def inventory(p):return {f.relative_to(p).as_posix():record(f) for f in p.rglob('*') if f.is_file()}
def write(n,v):(OUT/n).write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def tools():
 head=subprocess.check_output(['git','-C',str(TOOLS),'rev-parse','HEAD'],text=True).strip();assert head=='034b72ff703362500f07ccfbcf0e24408f144a60'
 assert not subprocess.check_output(['git','-C',str(TOOLS),'status','--porcelain','--untracked-files=no'],text=True).strip()
 fp=package_fingerprint();assert fp=='4d166c7fd5d299b50ae649693def6dc0fc160e984eba17e582d388b0d07d7ae9'
 return {'head':head,'package_fingerprint':fp,'source_path':str(TOOLS),'purpose':'separate immutable Python tools; SDK closure recorded independently'}
api=_Windows();frozen={};before=None;toolbefore=None;cache=None;result=None;passed=False
cachefiles=('CMakeCache.txt','build.ninja','.ninja_log','.ninja_deps','CMakeFiles/rules.ninja')
def cache_records():return {n:record(BUILD/n) for n in cachefiles}
(OUT/'producer.txt').write_bytes(Path(__file__).read_bytes())
try:
 toolbefore=tools();write('tools-before.json',toolbefore);before=source_closure(SDK);assert before['root']['head']=='d433acf6ed250e7ed5da781970b3963a51c56a26' and len(before)==8;write('SDK-source-before.json',before)
 mem=api.Memory();mem.length=ctypes.sizeof(mem);api.check(api.memory_status(ctypes.byref(mem)));assert mem.available_physical>=3*1024**3;write('memory.json',{'available_physical':int(mem.available_physical),'minimum_available':3*1024**3,'largest_child_limit':256*1024**2})
 for n in ('runtime-fixture-identity-windows-a2','runtime-a6','runtime-windows-assigned-sdk-a1','runtime-windows-composite-service-a2'):frozen[n]=inventory(BASE/n);write(n+'-before.json',frozen[n])
 cache=cache_records();write('cache-before.json',cache)
 for name in list(os.environ):
  if name.startswith(('TIMELEARNER_','TL_')):os.environ.pop(name)
 os.environ.update(TIMELEARNER_WINDOWS_SDK_SOURCE=str(SDK),TIMELEARNER_WINDOWS_PROCESS_OUTPUT=str(OUT/'legacy17'),TIMELEARNER_WINDOWS_DRAIN_OUTPUT=str(OUT/'drain9'))
 spec=json.loads((TOOLS/'Scripts/StructTrain/TimeLearner/specs/python-windows-owned-job-drain-v1.json').read_text(encoding='utf-8'))
 bindings={n:os.environ[n] for n in ('TIMELEARNER_WINDOWS_SDK_SOURCE','TIMELEARNER_WINDOWS_PROCESS_OUTPUT','TIMELEARNER_WINDOWS_DRAIN_OUTPUT')}
 assert all(not Path(bindings[n]).exists() for n in ('TIMELEARNER_WINDOWS_PROCESS_OUTPUT','TIMELEARNER_WINDOWS_DRAIN_OUTPUT'))
 write('worker-request.json',{'kind':'declared_unittest_worker_request','source':toolbefore,'SDK_source':before,'suite':spec,'runtime_environment':bindings,'execution_api':'unittest.TextTestRunner after maintained validation.preflight','model_runs':0})
 suite,_,_=preflight(spec,{});log=io.StringIO();actual=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
 (OUT/'unittest.log').write_text(log.getvalue(),encoding='utf-8')
 result={'kind':'declared_unittest_worker_result','executed_tests':actual.testsRun,'skipped':[{'test_id':t.id(),'reason':reason} for t,reason in actual.skipped],'failures':[t.id() for t,_ in actual.failures],'errors':[t.id() for t,_ in actual.errors],'assertion_status':'passed' if actual.wasSuccessful() and not actual.skipped and actual.testsRun==26 else 'failed','scientific_verdict':None,'production_validation_run_suite_used':False}
 write('actual-unittest-result.json',result);assert result['executed_tests']==26 and not result['skipped']
 closure=[]
 kernel=ctypes.WinDLL('kernel32',use_last_error=True);fn=kernel.OpenJobObjectW;fn.argtypes=(ctypes.c_ulong,ctypes.c_int,ctypes.c_wchar_p);fn.restype=ctypes.c_void_p
 for path in sorted(OUT.rglob('request.json')):
  doc=json.loads(path.read_text(encoding='utf-8'))
  if 'job_name' not in doc:continue
  result_path=path.parent/'result.json';child_result=json.loads(result_path.read_text(encoding='utf-8')) if result_path.is_file() else None
  if child_result is not None:assert child_result['all_processes_closed'] is True
  ctypes.set_last_error(0);handle=fn(4,False,doc['job_name'])
  if handle:
   try:assert api.pids(handle)==[]
   finally:api.close(handle)
   state='openable_empty'
  else:assert ctypes.get_last_error()==2;state='absent'
  closure.append({'result':path.relative_to(OUT).as_posix(),'job_name':doc['job_name'],'execution':None if child_result is None else child_result['execution'],'kernel_state':state})
 assert len(closure)>=20;write('owned-job-kernel-closure.json',closure);passed=result['assertion_status']=='passed'
except BaseException:
 (OUT/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8')
finally:
 guards={}
 for n,v in frozen.items():after=inventory(BASE/n);write(n+'-after.json',after);guards[n]=v==after
 if cache is not None:after=cache_records();write('cache-after.json',after);guards['cache']=after==cache
 if before is not None:after=source_closure(SDK);write('SDK-source-after.json',after);guards['SDK_source']=before==after
 if toolbefore is not None:after=tools();write('tools-after.json',after);guards['tools']=toolbefore==after
 write('terminal.json',{'passed':passed and all(guards.values()),'guards':guards,'executed_tests':None if result is None else result['executed_tests'],'skipped':None if result is None else result['skipped'],'actual_compile_count':0,'actual_native_tests':0,'model_runs':0,'scientific_worker_admitted':False})
raise SystemExit(0 if passed and all(guards.values()) else 1)
