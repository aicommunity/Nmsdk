from pathlib import Path
import ast,hashlib,importlib.util,json,os,sys,traceback,unittest
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;Q=C/'request.json';q=json.loads(Q.read_bytes());B=Path(q['base']);P=B/'readbacks'/(q['job_id']+'-prepare');A=Path(q['actor'])
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False)
def require(v,r):
 if not v:raise ValueError(r)
if len(sys.argv)>1 and sys.argv[1]=='_read':
 sys.path.insert(0,str(A))
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None
 try:
  before=_source_snapshot(A,q['actor_commit']);lease=pool.reserve(q['job_id']+'-contracts',[dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'read'),(P,'write')]],demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['preparation_maximum_bytes']),ttl_seconds=1200)
  suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_data2_cadence_catalogue')
  with(P/'tests.log').open('x',encoding='utf8')as f:r=unittest.TextTestRunner(stream=f,verbosity=2).run(suite)
  write(P/'tests.json',dict(testsRun=r.testsRun,errors=len(r.errors),failures=len(r.failures),skipped=len(r.skipped),new_Native_calls=0))
  require(r.testsRun==q['expected_contract_tests']and not(r.errors or r.failures or r.skipped),'long16_reader_contract_tests_failed')
  require(_source_snapshot(A,q['actor_commit'])==before,'long16_reader_contracts_changed_source')
 finally:
  if lease is not None:pool.release(lease['token'],note='Catalogue schema checks closed before real archived corpus readback.')
 from Scripts.StructTrain.TimeLearner.linux_closed_catalogue_reader import run
 run(Q)
else:
 require(not P.exists()and not A.exists(),'long16_reader_fresh_preparation');P.mkdir()
 sys.path.insert(0,q['bootstrap_actor'])
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None
 try:
  for name,digest in q['assets'].items():require(hashlib.sha256((C/name).read_bytes()).hexdigest()==digest,'long16_reader_asset_changed:'+name)
  lease=pool.reserve(q['job_id']+'-prepare',[dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'write'),(P,'write')]],demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['preparation_maximum_bytes']),ttl_seconds=1200)
  spec=importlib.util.spec_from_file_location('long16_reader_restore',C/'git_source_restore.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  write(P/'restore.json',module.restore_repository(A,json.loads((C/'actor-projection.json').read_bytes()),C))
  require(sum(_allocated_output_bytes(p)for p in (C,A,P))<=q['preparation_maximum_bytes'],'long16_reader_preparation_limit')
 except BaseException as e:write(P/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
 finally:
  if lease is not None:pool.release(lease['token'],note='Fresh exact script actor materialized; next phase uses a fresh interpreter.')
 os.execv(sys.executable,[sys.executable,'-B',str(C/'worker.py'),'_read'])
