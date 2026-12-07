from pathlib import Path
import sys,os,json,importlib.util,unittest,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent
log=(C/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
try:
 q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
 os.environ['TIMELEARNER_CLOSED_PRIMARY_WORKER']=str(C/'worker.py')
 spec=importlib.util.spec_from_file_location('closed_primary_declaration_tests',C/'declaration_tests.py');test=importlib.util.module_from_spec(spec);spec.loader.exec_module(test)
 begun=time.monotonic();result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test))
 report=dict(testsRun=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures),wall_seconds=time.monotonic()-begun,new_Native_calls=0)
 (C/'declaration-tests.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
 assert report['testsRun']==7 and not any(report[k]for k in ('skipped','errors','failures')),repr(report)
 spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.closed_primary_selected_worker',C/'worker.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 module.run(C/'request.json')
except BaseException as e:
 (C/'bootstrap-failure.json').write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc()),indent=2)+'\n','utf8');raise
