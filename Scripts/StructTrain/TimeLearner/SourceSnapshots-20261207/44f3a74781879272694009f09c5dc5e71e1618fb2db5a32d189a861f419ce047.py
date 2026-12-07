from pathlib import Path
import os,sys,json,subprocess,hashlib,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(R),str(T)]
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from tl_remote_api_20261130 import control_dispatch
old=json.loads((T/'tl-Jump12-ClassicRs-long16-reader-dispatch-20261202.json').read_bytes())
job='Jump12-ClassicRs-balanced-long16-independent-reader-20261202-r2';D=T/(job+'-controls');assert not D.exists();D.mkdir()
head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
projection=build_projection(R,head,['Scripts/'],D/'actor.pack');projection['pack']['path']='actor.pack';(D/'actor-projection.json').write_text(json.dumps(projection,indent=2)+'\n','utf8')
receiver=T/'long16-reader-r2-offline-receiver-20261202';assert not receiver.exists();receipt=restore_repository(receiver,projection,D)
(D/'git_source_restore.py').write_bytes((R/'Scripts/StructTrain/TimeLearner/git_source_restore.py').read_bytes())
q=old['request'];B=q['base'];A=B+'/operators/closed-catalogue-reader-'+head[:12]+'-20261202'
q.update(job_id=job,unit='timelearner-'+job,actor=A,actor_commit=head,
    bootstrap_actor=B+'/operators/split-output-archive-55405cc0632a-20261202',
    preparation_maximum_bytes=64*1024**2,expected_contract_tests=12,offline_actor_restore=receipt)
name='Scripts/StructTrain/TimeLearner/linux_closed_catalogue_reader.py';raw=subprocess.check_output(['git','-C',str(R),'show',head+':'+name])
q['reader_module']=dict(path=A+'/'+name,size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
q['production_module_source'].update(commit=head,git_blob=subprocess.check_output(['git','-C',str(R),'rev-parse',head+':'+name],text=True).strip())
for key in ('predecessor_unit','predecessor_invocation_id','maximum_wait_seconds'):q.pop(key,None)
worker="""from pathlib import Path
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
"""
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q['assets']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.is_file()and p.name!='worker.py'}
q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('12',B,job,D,memory=q['memory_bytes'],wall=21600,transport_timeout=160,cpu_quota_percent=100)
(T/'tl-Jump12-long16-reader-dispatch-20261202-r2.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,root_actor=head,launch=launch,expected_contract_tests=12,new_Native_calls=0)))
