from pathlib import Path
import os,sys,json,hashlib,unittest,importlib.util,traceback,shutil
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
assert not O.exists();O.mkdir();before=_source_snapshot(A,q['actor_commit'])
try:
 for name,digest in q['assets'].items():assert hashlib.sha256((C/name).read_bytes()).hexdigest()==digest
 for key in ['source_manifest','runtime']:
  assert file_record(Path(q[key]['path']))==q[key]
 source=Path(q['source_manifest']['path']).parent/'native/job.json';fixture=O/'fixture';fixture.mkdir()
 shutil.copyfile(source,fixture/'job.json');shutil.copyfile(Path(q['runtime']['path']),fixture/'runtime.json')
 assert file_record(source)['sha256']==file_record(fixture/'job.json')['sha256']
 os.environ['TIMELEARNER_ITI_SOURCE']=str(fixture)
 def module(name,path):
  assert name not in sys.modules;spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
 module('Scripts.StructTrain.TimeLearner.linux_parallel_frozen_orders',C/'linux_parallel_frozen_orders.py')
 tests=[module('Scripts.StructTrain.TimeLearner.tests.'+name[:-3],C/name)for name in ['test_linux_parallel_frozen_orders.py','test_frozen_physical_order_design.py']]
 suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m)for m in tests);expected=suite.countTestCases()
 with (O/'test.log').open('x',encoding='utf-8',buffering=1)as stream:
  test_result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 receipt=dict(testsRun=test_result.testsRun,expected_tests=expected,failures=len(test_result.failures),errors=len(test_result.errors),skipped=len(test_result.skipped),log=file_record(O/'test.log'),new_Native_calls=0,tested_module_sha256=q['assets']['linux_parallel_frozen_orders.py'],actual_frozen_source=file_record(source),actual_Linux_ledger=True,source_root_commit=q['source_root_commit'])
 write(O/'tests.json',receipt)
 assert test_result.wasSuccessful()and test_result.testsRun==expected and expected==q['expected_tests']and not test_result.skipped
 assert _source_snapshot(A,q['actor_commit'])==before
 write(O/'terminal.json',dict(execution='completed',testsRun=test_result.testsRun,skipped=0,tests=file_record(O/'tests.json'),new_Native_calls=0,source_bytes_unchanged=True,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
