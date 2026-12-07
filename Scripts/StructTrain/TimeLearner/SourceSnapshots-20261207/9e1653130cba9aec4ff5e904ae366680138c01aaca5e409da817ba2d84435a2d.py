from pathlib import Path
import os,sys,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
j='Jump12-BranchRs-cadence32-Data2-full-primary-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
for name in ['external_archive.py','closed_primary_bundle.py','linux_closed_cadence_data2_archive.py']:
 raw=(R/'Scripts/StructTrain/TimeLearner'/name).read_bytes();ast.parse(raw,feature_version=(3,10));(D/name).write_bytes(raw)
worker=r'''from pathlib import Path
import sys,os,json,hashlib,importlib.util,traceback
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve().parent;q=json.loads((C/'request.json').read_bytes());A=Path(q['actor']);sys.path.insert(0,str(A))
try:
 for name,digest in q['assets'].items():assert hashlib.sha256((C/name).read_bytes()).hexdigest()==digest
 def module(name,path):
  assert name not in sys.modules;spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
 module('Scripts.StructTrain.TimeLearner.external_archive',C/'external_archive.py')
 module('Scripts.StructTrain.TimeLearner.closed_primary_bundle',C/'closed_primary_bundle.py')
 m=module('Scripts.StructTrain.TimeLearner.linux_closed_cadence_data2_archive',C/'linux_closed_cadence_data2_archive.py');m.run(C/'request.json')
except BaseException as e:
 p=C/'startup-or-operation-failure.json'
 if not p.exists():p.write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0),indent=2)+'\n')
 raise
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf-8');source=json.loads((R/'Docs/StructTrain/TimeLearner/BranchRsCadence32Complete-20261201.json').read_bytes())['result']
q=dict(kind='timelearner_closed_cadence_Data2_archive',schema_version=1,job_id=j,unit='timelearner-'+j,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/frozen-cadence-91d2b4f25720-20261201',actor_commit='91d2b4f25720f25c21a8e919597b017febb35465',source='/home/user/Nmsdk-experiments/readbacks/branch-rs-tau-cquarter-cadence32-jump12-20261201',source_terminal=source['terminal'],source_unit='timelearner-branch-rs-tau-cquarter-cadence32-jump12-20261201.service',source_invocation_id='5b78d00c0e9a4416812345979739996e',data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive_root='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',memory_bytes=1536*1024**2,maximum_local_output_bytes=16*1024**2,maximum_data_bytes=8*1024**3,maximum_source_bytes=16*1024**3,maximum_archive_bytes=2*1024**3,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),assets={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.name!='worker.py'},source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),scientific_verdict=None)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8');print(json.dumps(control_dispatch('12',q['base'],j,D,memory=q['memory_bytes'],wall=14400),ensure_ascii=False))
