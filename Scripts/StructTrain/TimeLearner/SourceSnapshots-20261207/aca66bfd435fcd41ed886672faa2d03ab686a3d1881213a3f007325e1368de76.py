from pathlib import Path
import sys,json,hashlib,importlib.util,traceback,unittest
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
try:
 for name,digest in q['assets'].items():assert hashlib.sha256((C/name).read_bytes()).hexdigest()==digest
 def module(name,path):
  assert name not in sys.modules;spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
 for name in ['external_archive','closed_primary_bundle']:module('Scripts.StructTrain.TimeLearner.'+name,C/(name+'.py'))
 current=module('Scripts.StructTrain.TimeLearner.linux_closed_cadence_data2_archive',C/'linux_closed_cadence_data2_archive.py')
 tests=module('Scripts.StructTrain.TimeLearner.tests.test_closed_cadence_data2_archive',C/'test_closed_cadence_data2_archive.py')
 with(C/'source-selection-tests.log').open('x',encoding='utf-8',buffering=1)as stream:
  result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
 receipt=dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),tested_module_sha256=q['assets']['linux_closed_cadence_data2_archive.py'],new_Native_calls=0)
 (C/'source-selection-tests.json').write_text(json.dumps(receipt,indent=2)+'\n','utf-8')
 assert result.wasSuccessful()and result.testsRun==5 and not result.skipped
 current.main([str(C/'request.json')])
except BaseException as e:
 (C/'startup-or-operation-failure.json').write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc()),indent=2)+'\n','utf-8');raise
