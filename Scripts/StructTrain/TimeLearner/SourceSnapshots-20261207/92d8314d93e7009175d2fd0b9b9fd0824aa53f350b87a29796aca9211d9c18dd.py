from pathlib import Path
import os,sys,json,subprocess,hashlib,ast
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R));sys.path.insert(0,str(T))
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from tl_remote_api_20261130 import control_dispatch
root=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();assert root.startswith('484a9626c6')
job='Worker4-migration467-primary-multiple-source-controls-20261205-r1';C=T/(job+'-controls');assert not C.exists();C.mkdir()
projection=build_projection(R,root,['Scripts/StructTrain/TimeLearner/','Scripts/StructTrain/Classifier/','AGENTS.md','.gitignore','.gitattributes','.gitmodules'],C/'operator.pack');projection['pack']['path']='operator.pack';(C/'projection.json').write_text(json.dumps(projection,indent=2)+'\n','utf8')
worker='''from pathlib import Path
import os,sys,json,hashlib
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());A=Path(q['actor']);B=Path(q['base'])
if q.get('prepare_actor'):
 sys.path.insert(0,q['bootstrap_actor'])
 from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
 O=B/'readbacks'/(q['job_id']+'-source-preparation');O.mkdir();pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
 lease=pool.reserve(q['job_id']+'-source-preparation',[dict(path=str(p),access=a)for p,a in [(Path(q['bootstrap_actor']),'read'),(C,'read'),(A,'write'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2))
 try:
  result=restore_repository(A,json.loads((C/'projection.json').read_bytes()),C)
  assert result['commit']==q['actor_commit']
  write_json_record(O/'terminal.json',dict(execution='completed',source=result,new_Native_calls=0),output_root=O)
 finally:pool.release(lease['token'],note='Current primary collector source restored; its own publication reservation follows.')
os.execv(sys.executable,[sys.executable,'-B',str(A/'Scripts/StructTrain/TimeLearner/acceptance_primary.py'),str(C/'request.json')])
'''
ast.parse(worker,feature_version=(3,10));(C/'worker.py').write_bytes(worker.encode())
q=dict(kind='timelearner_closed_acceptance_primary_request',schema_version=1,job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/acceptance-primary-'+root[:12]+'-20261205',actor_commit=root,source_job='Worker4-migration467-production-cli-20261205-r1',source_control_commit='a2476307ed47596e6c6c0f33b7ebfe29878f9c76',source_kind='migration_cli',expected_source_records=467,data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',data_registry='/home/user/Nmsdk-experiments/closed-cadence-data2-volume-20261201.sqlite3',minimum_metadata_free_bytes=32*1024**3,maximum_output_bytes=128*1024**2,reused_control_directories=['/home/user/Nmsdk-experiments/requests/Worker4-migration400-production-cli-20261203','/home/user/Nmsdk-experiments/requests/Worker4-migration463-production-cli-20261205-r1'],prepare_actor=True,bootstrap_actor='/home/user/Nmsdk-experiments/operators/migration467-cli-c1d0173582e1-20261205',worker_sha256=hashlib.sha256(worker.encode()).hexdigest(),purpose='Production multiple-control-directory primary collector: all467 verified Git source records, restore-path negative and exact400+463 reused source packets. Explicit two-parent allowlist, no source changes/old scripts or Native. Fresh own source restored from exact Git before publication; Main1GiB,128MiB local/Data2,32GiB disk floor.')
(C/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
v=control_dispatch('4',q['base'],job,C,memory=1024**3,wall=1800);(T/(job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))
