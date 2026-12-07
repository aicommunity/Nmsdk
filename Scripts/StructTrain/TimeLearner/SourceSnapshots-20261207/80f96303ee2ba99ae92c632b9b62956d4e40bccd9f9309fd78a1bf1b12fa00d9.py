from pathlib import Path
import sys,json,traceback,importlib.util
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent
log=(C/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
try:
 q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
 import os,unittest,time
 os.environ['TIMELEARNER_CORE_RECOGNITION_READER']=str(C/'worker.py')
 ts=importlib.util.spec_from_file_location('declared_corpus_tests',C/'declaration-tests.py');test=importlib.util.module_from_spec(ts);ts.loader.exec_module(test)
 result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test))
 from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
 write_json_record(C/'declaration-tests.json',dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),new_Native_calls=0),output_root=C)
 assert result.testsRun==7 and not result.skipped and result.wasSuccessful()
 spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.closed_core_reader_selected',C/'worker.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 module.run(C/'request.json')
except BaseException as e:
 (C/'bootstrap-failure.json').write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc()),indent=2)+chr(10),'utf8');raise
