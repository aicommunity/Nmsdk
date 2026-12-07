from pathlib import Path
import json,hashlib,os,sys,ast,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
job='Worker4-ClassicNs-cadence32-primary-Data2-20261202';D=T/(job+'-controls');assert not D.exists();D.mkdir()
commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();projection=build_projection(R,commit,['Scripts/'],D/'actor.pack');projection['pack']['path']='actor.pack';(D/'actor-projection.json').write_text(json.dumps(projection,indent=2)+'\n','utf8')
receiver=T/'cadence32-archive-actor-offline-receiver-20261202';assert not receiver.exists();receipt=restore_repository(receiver,projection,D)
(D/'git_source_restore.py').write_bytes((R/'Scripts/StructTrain/TimeLearner/git_source_restore.py').read_bytes())
s=json.loads((T/'tl-Worker4-Ns32-archive-source-shape-20261202.json').read_bytes());base='/home/user/Nmsdk-experiments';actor=base+'/operators/cadence32-archive-'+commit[:12]+'-20261202'
q=dict(kind='timelearner_closed_cadence_Data2_archive',schema_version=4,base=base,job_id=job,unit='timelearner-'+job,actor=actor,actor_commit=commit,bootstrap_actor=base+'/operators/publication-LT-67050207245b-20261201',bootstrap_commit='67050207245b799da061609fe654009069265cd5',source=s['source'],source_terminal=s['terminal'],source_unit='timelearner-classic-ns-tau-cquarter-cadence32-worker4-20261201.service',source_invocation_id='f281a2ea828746a6b30d64010bd2762f',source_protocol='cyclic_cadence_32',expected_case_ids=s['phases'],source_declared_conditions=s['terminal_brief']['control_git']['declared_conditions'],source_directories=[s['source']],model_revision=s['terminal_brief']['model_revision'],threshold=s['terminal_brief']['threshold'],control_repositories=[dict(path=base+'/requests/classic-ns-tau-cquarter-cadence32-worker4-20261201',commit=s['source_control_commit'])],auxiliary_records=[],minimum_local_free_bytes=32*1024**3,maximum_control_pack_bytes=8*1024**2,memory_bytes=2*1024**3,maximum_local_output_bytes=64*1024**2,maximum_data_bytes=6*1024**3,maximum_source_bytes=16*1024**3,maximum_archive_bytes=2*1024**3,maximum_wait_seconds=172800,data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive_root='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',new_Native_calls=0,expected_contract_tests=30,preparation_maximum_bytes=32*1024**2,offline_actor_restore=receipt)
worker=r'''from pathlib import Path
import ast,hashlib,importlib.util,json,os,subprocess,sys,time,traceback,unittest
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;Q=C/'request.json';q=json.loads(Q.read_bytes());B=Path(q['base']);P=B/'readbacks'/(q['job_id']+'-prepare');A=Path(q['actor'])
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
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
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8');q['assets']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.is_file()and p.name!='worker.py'};q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,actor=actor,actor_commit=commit,actor_files=projection['selected_files'],packet_bytes=projection['pack']['bytes'],local_prepare_limit_MiB=32,main_memory_GiB=2,archive_limit_GiB=2,source_cases=32,new_Native_calls=0)))
