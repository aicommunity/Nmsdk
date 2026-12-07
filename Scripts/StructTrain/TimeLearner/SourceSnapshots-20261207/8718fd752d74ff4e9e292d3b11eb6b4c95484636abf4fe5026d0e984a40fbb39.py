from pathlib import Path
import os,sys,json,ast,hashlib,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
j='M40-closed-order-archive-reader-metadata-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
for path in ['linux_closed_cadence_data2_archive.py','linux_data2_cadence_gallery.py','tests/test_closed_cadence_data2_archive.py','tests/test_data2_cadence_catalogue.py']:
 raw=(R/'Scripts/StructTrain/TimeLearner'/path).read_bytes();ast.parse(raw,feature_version=(3,10));(D/Path(path).name).write_bytes(raw)
worker=r'''from pathlib import Path
import sys,json,hashlib,importlib.util,traceback,unittest
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
assert not O.exists();O.mkdir();before=_source_snapshot(A,q['actor_commit'])
try:
 for name,digest in q['assets'].items():assert hashlib.sha256((C/name).read_bytes()).hexdigest()==digest
 def module(name,path):
  assert name not in sys.modules;spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
 module('Scripts.StructTrain.TimeLearner.linux_closed_cadence_data2_archive',C/'linux_closed_cadence_data2_archive.py')
 reader=module('Scripts.StructTrain.TimeLearner.linux_data2_cadence_gallery',C/'linux_data2_cadence_gallery.py')
 modules=[module('Scripts.StructTrain.TimeLearner.tests.'+n[:-3],C/n)for n in ['test_closed_cadence_data2_archive.py','test_data2_cadence_catalogue.py']]
 with(O/'test.log').open('x',encoding='utf-8',buffering=1)as stream:
  result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m)for m in modules))
 receipt=dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),log=file_record(O/'test.log'),new_Native_calls=0,tested_assets=q['assets'])
 write(O/'tests.json',receipt);assert result.wasSuccessful()and result.testsRun==11 and not result.skipped
 source=Path(q['actual_catalogue']['path']);assert file_record(source)==q['actual_catalogue'];original=json.loads(source.read_bytes());rows=reader.catalogue_cases(original)
 assert len(rows)==32 and file_record(source)==q['actual_catalogue']
 write(O/'actual-catalogue.json',dict(source=q['actual_catalogue'],complete_cases=len(rows),observations=original['complete_observations'],one_model_revision=True,one_actual_threshold=True,new_Native_calls=0))
 assert _source_snapshot(A,q['actor_commit'])==before
 write(O/'terminal.json',dict(execution='completed',testsRun=result.testsRun,skipped=0,tests=file_record(O/'tests.json'),actual_catalogue=file_record(O/'actual-catalogue.json'),new_Native_calls=0,full_new16_archive_and_reader_not_yet_performed=True,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf-8')
B='/media/user/Data/TimeLearnerRefactor'
q=dict(kind='timelearner_closed_order_archive_reader_metadata_proof',schema_version=1,job_id=j,unit='timelearner-'+j,base=B,actor=B+'/operators/report-cache-timing-4188fa7749db-20261201',actor_commit='4188fa7749dbce937ebaa18597cb5c1df4e27d3e',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),assets={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.name!='worker.py'},actual_catalogue=dict(path='/media/user/Data/Nmsdk-StructTrainExpArchive/experiments/2026-12-01/Jump12-BranchRs-cadence32-Data2-full-primary-20261201-reference-bytes-r2.json',size=40754,sha256='d8caec2f07a1d1d3896f9f3e0603cdf7554e367b89efc93198420726201172f2'),source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip())
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8');print(json.dumps(control_dispatch('17',B,j,D,memory=1024**3,wall=900),ensure_ascii=False))
