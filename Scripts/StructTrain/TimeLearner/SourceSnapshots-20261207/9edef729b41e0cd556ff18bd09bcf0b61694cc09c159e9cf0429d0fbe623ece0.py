from pathlib import Path
import os,sys,json,ast,hashlib,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
v=json.loads(json.loads((T/'tl-cycle-balanced16-archive-source-inputs-20261201-20261130.json').read_bytes())['stdout'])
j='Jump12-BranchRs-balanced-short16-Data2-full-primary-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
for path in ['linux_closed_cadence_data2_archive.py','closed_primary_bundle.py','external_archive.py','tests/test_closed_cadence_data2_archive.py']:
 raw=(R/'Scripts/StructTrain/TimeLearner'/path).read_bytes();ast.parse(raw,feature_version=(3,10));(D/Path(path).name).write_bytes(raw)
worker=r'''from pathlib import Path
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
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf-8')
B='/home/user/Nmsdk-experiments';S=B+'/readbacks/branch-rs-balanced-short16-parallel4-jump12-20261201-r2'
q=dict(kind='timelearner_closed_cadence_Data2_archive',schema_version=2,source_protocol='balanced_orders',job_id=j,unit='timelearner-'+j,base=B,actor=B+'/operators/frozen-cadence-91d2b4f25720-20261201',actor_commit='91d2b4f25720f25c21a8e919597b017febb35465',source=S,source_terminal=v['source_terminal'],source_unit='timelearner-branch-rs-balanced-short16-parallel4-jump12-20261201-r2.service',source_invocation_id='c7a72d5527554b9da1c4914ab4c8f937',source_directories=[S,S.removesuffix('-r2')],control_repositories=v['control_repositories'],auxiliary_records=v['auxiliary_records'],expected_case_ids=[p+'-'+str(i)for p in ['reset','preserve']for i in range(8)],model_revision='5a9b2e20f3e972d09b9d5c474deb49a153aeca5a5d26c307fae648d2b8696202',threshold=.07104421360862034,data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive_root='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',memory_bytes=1536*1024**2,maximum_local_output_bytes=16*1024**2,maximum_data_bytes=8*1024**3,maximum_source_bytes=12*1024**3,maximum_archive_bytes=2*1024**3,maximum_wait_seconds=172800,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),assets={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.name!='worker.py'},source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),scientific_verdict=None)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8')
print(json.dumps(control_dispatch('12',B,j,D,memory=q['memory_bytes'],wall=196000),ensure_ascii=False))
