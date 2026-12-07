from pathlib import Path
import os,sys,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
v=json.loads(json.loads((T/'tl-cycle-Jump12-parallel-order-source-inputs-20261201-20261130.json').read_bytes())['stdout']);source=v['campaign'];j='Jump12-parallel-orders-preflight-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
for name,path in [('linux_parallel_frozen_orders.py','linux_parallel_frozen_orders.py'),('test_linux_parallel_frozen_orders.py','tests/test_linux_parallel_frozen_orders.py')]:
 raw=(R/'Scripts/StructTrain/TimeLearner'/path).read_bytes();ast.parse(raw,feature_version=(3,10));(D/name).write_bytes(raw)
worker=r'''from pathlib import Path
import sys,os,json,hashlib,importlib.util,unittest,io,shutil,traceback
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
assert not O.exists();O.mkdir();before=_source_snapshot(A,q['actor_commit'])
try:
 for name,digest in q['assets'].items():assert hashlib.sha256((C/name).read_bytes()).hexdigest()==digest
 fixture=O/'fixture';fixture.mkdir();original=Path(q['source_manifest']['path']).parent/'native/job.json';original_record=file_record(original);shutil.copyfile(original,fixture/'job.json');shutil.copyfile(q['runtime']['path'],fixture/'runtime.json');assert file_record(original)==original_record and file_record(fixture/'job.json')['sha256']==original_record['sha256'];os.environ['TIMELEARNER_ITI_SOURCE']=str(fixture)
 def module(name,path):
  assert name not in sys.modules;spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
 module('Scripts.StructTrain.TimeLearner.linux_parallel_frozen_orders',C/'linux_parallel_frozen_orders.py')
 tests=module('Scripts.StructTrain.TimeLearner.tests.test_linux_parallel_frozen_orders',C/'test_linux_parallel_frozen_orders.py')
 from Scripts.StructTrain.TimeLearner.tests import test_frozen_physical_order_design as design_tests
 suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(tests),unittest.defaultTestLoader.loadTestsFromModule(design_tests)])
 expected=suite.countTestCases();stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 receipt=dict(testsRun=result.testsRun,expected_tests=expected,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),log=stream.getvalue(),new_Native_calls=0,actual_Linux_SQLite_and_proc_used=True,original_frozen_job=original_record,source_root_commit=q['source_root_commit'],Native_parallel_integration_not_yet_performed=True)
 write(O/'tests.json',receipt);assert result.wasSuccessful()and result.testsRun==expected and expected>=7 and not result.skipped
 assert _source_snapshot(A,q['actor_commit'])==before and file_record(original)==original_record
 write(O/'terminal.json',dict(execution='completed',testsRun=result.testsRun,skipped=0,tests=file_record(O/'tests.json'),new_Native_calls=0,actual_source_declaration_tests_passed=True,Native_parallel_integration_pending=True,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf-8')
q=dict(kind='timelearner_parallel_orders_metadata_preflight',schema_version=1,job_id=j,unit='timelearner-'+j,base='/home/user/Nmsdk-experiments',actor=v['actor'],actor_commit=v['actor_commit'],source_manifest=source['source_manifest'],runtime=source['runtime'],worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),assets={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.name!='worker.py'},source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip())
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8');print(json.dumps(control_dispatch('12',q['base'],j,D,memory=4*1024**3,wall=1800),ensure_ascii=False))
