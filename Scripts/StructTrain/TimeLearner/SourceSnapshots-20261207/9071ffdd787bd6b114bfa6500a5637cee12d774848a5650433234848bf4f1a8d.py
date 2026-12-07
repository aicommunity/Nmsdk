from pathlib import Path
import os,sys,json,subprocess,traceback,unittest,hashlib
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8');os.environ['PATH']='C:/Program Files/Git/cmd;'+os.environ['PATH']
base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-windows-execution-a1';sdk=base/'source-4b4f32262-a4'
out=base/'jobs/windows-execution-controls-a3';out.mkdir(exist_ok=False)
def write(name,value):(out/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def git(p,*a):return subprocess.check_output(['git','-C',str(p),*a],text=True).strip()
(out/'producer.txt').write_bytes(Path(__file__).read_bytes())
passed=False;result=None
try:
 assert git(source,'rev-parse','HEAD')=='69910b0480273501c1741b7f3580f29ec6e49c6e'
 assert not git(source,'status','--porcelain','--untracked-files=no')
 assert git(sdk,'rev-parse','HEAD')=='a1d722259a6fe89a91a289080aa546168be5966a'
 sys.path.insert(0,str(source));os.environ['TIMELEARNER_WINDOWS_SDK_SOURCE']=str(sdk)
 os.environ['TIMELEARNER_WINDOWS_PROCESS_OUTPUT']=str(out/'tests')
 from Scripts.StructTrain.TimeLearner import windows_process
 from Scripts.StructTrain.TimeLearner.runtime import source_closure
 before=source_closure(sdk);write('cpp-source-before.json',before)
 write('worker-context.json',{'pid':os.getpid(),'provider_root':git(source,'rev-parse','HEAD'),'cpp_root':git(sdk,'rev-parse','HEAD'),'provider_sha256':hashlib.sha256(Path(windows_process.__file__).read_bytes()).hexdigest(),'numerical_nmsdk_models_executed':False,'scientific_worker_admitted':False})
 suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_windows_process.WindowsProcessTest')
 assert suite.countTestCases()==10
 with (out/'unittest.log').open('x',encoding='utf-8') as log:result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
 write('test-result.json',{'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'successful':result.wasSuccessful()})
 after=source_closure(sdk);write('cpp-source-after.json',after);assert after==before
 assert result.wasSuccessful() and result.testsRun==10 and not result.skipped
 passed=True
except BaseException as error:write('exception.json',{'reason':str(error),'traceback':traceback.format_exc()})
finally:
 write('terminal.json',{'controls_passed':passed,'numerical_nmsdk_models_executed':False,'scientific_worker_admitted':False,'whole_plan_complete':False})
 print('FINISHED',passed,flush=True)

raise SystemExit(0 if passed else 1)
