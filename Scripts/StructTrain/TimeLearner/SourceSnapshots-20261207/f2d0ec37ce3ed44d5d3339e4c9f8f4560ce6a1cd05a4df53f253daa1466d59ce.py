from pathlib import Path
import ctypes as C,io,json,os,sys,unittest
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());sys.path.insert(0,q['actor']);sys.dont_write_bytecode=True
k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;k.SetPriorityClass.argtypes=[C.c_void_p,C.c_ulong];assert k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
os.environ['TIMELEARNER_PHYSICAL_REPEAT_SOURCE_CONTROLS']=q['source_controls'];os.environ['TIMELEARNER_PHYSICAL_REPEAT_PYTHON_ROOT']=q['python_root']
suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_actual_physical_repeat_preparation');stream=io.StringIO();r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);result=dict(testsRun=r.testsRun,successful=r.wasSuccessful(),failures=[(str(t),x)for t,x in r.failures],errors=[(str(t),x)for t,x in r.errors],skipped=[(str(t),x)for t,x in r.skipped],output=stream.getvalue(),actual_closed_source=q['source_controls'],native_model_calculated=False,scientific_verdict=None);(c/'test-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));assert r.testsRun==6 and r.wasSuccessful()and not r.skipped
