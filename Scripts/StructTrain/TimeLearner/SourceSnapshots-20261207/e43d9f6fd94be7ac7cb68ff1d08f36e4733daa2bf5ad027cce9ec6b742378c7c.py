from pathlib import Path
import ast,hashlib,importlib.util,json,os,subprocess,sys,time,traceback,unittest
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;Q=C/'request.json';q=json.loads(Q.read_bytes());B=Path(q['base']);P=B/'readbacks'/(q['job_id']+'-prepare');A=Path(q['actor'])
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False)
def require(v,r):
 if not v:raise ValueError(r)
def card(p):
 p=Path(p);raw=p.read_bytes();return dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
if len(sys.argv)>1 and sys.argv[1]=='_archive':
 sys.path.insert(0,str(A))
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None
 try:
  before=_source_snapshot(A,q['actor_commit']);lease=pool.reserve(q['job_id']+'-contracts',resources=[dict(path=str(A),access='read'),dict(path=str(C),access='read'),dict(path=str(P),access='write')],demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['preparation_maximum_bytes']),ttl_seconds=1200)
  modules=['Scripts.StructTrain.TimeLearner.tests.test_closed_cadence_data2_archive','Scripts.StructTrain.TimeLearner.tests.test_closed_primary_bundle','Scripts.StructTrain.TimeLearner.tests.test_closed_split_output']
  suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n)for n in modules)
  with(P/'tests.log').open('x',encoding='utf8')as f:r=unittest.TextTestRunner(stream=f,verbosity=2).run(suite)
  result=dict(testsRun=r.testsRun,errors=len(r.errors),failures=len(r.failures),skipped=len(r.skipped),real_native_experiments_run=0);write(P/'tests.json',result)
  require(r.testsRun==q['expected_contract_tests']and not(r.errors or r.failures or r.skipped),'cadence32_archive_contract_tests_not_passed')
  require(_source_snapshot(A,q['actor_commit'])==before,'cadence32_archive_actor_changed')
 finally:
  if lease is not None:pool.release(lease['token'],note='Exact actor and all contract tests closed before archive Main acquisition.')
 # This fresh interpreter never imported the historical bootstrap package.
 from Scripts.StructTrain.TimeLearner.linux_closed_cadence_data2_archive import run
 run(Q)
else:
 require(not P.exists()and not A.exists(),'cadence32_archive_fresh_preparation_required');P.mkdir()
 sys.path.insert(0,q['bootstrap_actor'])
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None
 try:
  for n,digest in q['assets'].items():require(card(C/n)['sha256']==digest,'cadence32_archive_control_asset_changed:'+n)
  capacity=pool.inspect()['capacity'];require(q['memory_bytes']<=capacity['memory_bytes']and q['preparation_maximum_bytes']<=capacity['disk_bytes'],'cadence32_archive_prepare_capacity')
  lease=pool.reserve(q['job_id']+'-prepare',resources=[dict(path=str(C),access='read'),dict(path=str(A),access='write'),dict(path=str(P),access='write')],demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['preparation_maximum_bytes']),ttl_seconds=1200)
  spec=importlib.util.spec_from_file_location('cadence32_archive_restore',C/'git_source_restore.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  receipt=module.restore_repository(A,json.loads((C/'actor-projection.json').read_bytes()),C);write(P/'actor-restore.json',receipt)
  require(sum(_allocated_output_bytes(p)for p in [C,A,P])<=q['preparation_maximum_bytes'],'cadence32_archive_prepare_output_bound')
 except BaseException as e:write(P/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
 finally:
  if lease is not None:pool.release(lease['token'],note='Actor materialization closed; next phase uses a fresh Python process.')
 os.execv(sys.executable,[sys.executable,'-B',str(C/'worker.py'),'_archive',str(Q)])
