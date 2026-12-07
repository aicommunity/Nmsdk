from pathlib import Path
import sys,os,json,hashlib,importlib.util,unittest,io,traceback
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
assert not O.exists();O.mkdir();before=_source_snapshot(A,q['actor_commit'])
try:
 for name,digest in q['assets'].items():assert hashlib.sha256((C/name).read_bytes()).hexdigest()==digest
 def module(name,path):
  assert name not in sys.modules;spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
 current=module('Scripts.StructTrain.TimeLearner.linux_parallel_frozen_orders',C/'linux_parallel_frozen_orders.py')
 tests=module('Scripts.StructTrain.TimeLearner.tests.test_linux_parallel_frozen_orders',C/'test_linux_parallel_frozen_orders.py')
 with (O/'test.log').open('x',encoding='utf-8',buffering=1)as stream:
  suite=unittest.defaultTestLoader.loadTestsFromModule(tests);expected=suite.countTestCases();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 receipt=dict(testsRun=result.testsRun,expected_tests=expected,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),log=file_record(O/'test.log'),new_Native_calls=0,actual_Linux_SQLite_and_proc_used=True,source_root_commit=q['source_root_commit'],tested_module_sha256=q['assets']['linux_parallel_frozen_orders.py'],Native_parallel_integration_not_yet_performed=True)
 write(O/'tests.json',receipt);assert result.wasSuccessful()and result.testsRun==expected and expected==9 and not result.skipped
 from Scripts.StructTrain.TimeLearner.contained_process import inspect
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
 old=B/'readbacks/branch-rs-balanced-short16-parallel4-jump12-20261201';reusable={};details={}
 assert (old/'failure.json').is_file() and json.loads((old/'failure.json').read_bytes())['reason']=="KeyError('memory_max')"
 recovery=module('Scripts.StructTrain.TimeLearner.recover_closed_physical_case',C/'recover_closed_physical_case.py')
 original_controls=B/'requests'/old.name
 recovery.recover(old/'reset-1',O,original_controls/'request.json',json.loads((original_controls/'declared-cases.json').read_bytes()))
 for case_id in ['reset-0','reset-1']:
  P=old/case_id;terminal=P/('terminal.json'if case_id=='reset-0'else'postprocessing-recovered-terminal.json');row=json.loads(terminal.read_bytes());assert row['execution']=='completed'and row['validity']=='valid'
  outer=inspect(P/'controller/contained');inner=inspect(P/'run/process/contained')
  current.verify_closed_limits(P/'controller/contained',outer,2*1024**3);current.verify_closed_limits(P/'run/process/contained',inner,1024**3)
  result=json.loads((P/'controller/result.json').read_bytes());assert result['all_processes_closed']and result['execution']==('completed'if case_id=='reset-0'else'process_error')
  M=Path(row['native_manifest']['path']);assert file_record(M)==row['native_manifest'];assert audit_run_manifest(M)['run_evidence_consistent']
  reusable[case_id]=file_record(terminal);details[case_id]=dict(counts=row['counts'],timing=row['timing'],native_manifest=file_record(M),Python_result=file_record(P/'controller/result.json'))
 write(O/'verified-completed-cases.json',dict(cases=reusable,details=details,old_failure=file_record(old/'failure.json'),new_Native_calls=0))
 assert _source_snapshot(A,q['actor_commit'])==before
 write(O/'terminal.json',dict(execution='completed',testsRun=result.testsRun,skipped=0,tests=file_record(O/'tests.json'),verified_completed_cases=file_record(O/'verified-completed-cases.json'),new_Native_calls=0,tested_module_sha256=q['assets']['linux_parallel_frozen_orders.py'],Native_parallel_integration_pending=True,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
