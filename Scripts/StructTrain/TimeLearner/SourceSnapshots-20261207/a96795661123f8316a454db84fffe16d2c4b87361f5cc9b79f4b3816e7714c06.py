from pathlib import Path
import os,sys,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
j='Jump12-Data2-archive-reference-proof-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
for name,path in [('external_archive.py','external_archive.py'),('test_external_archive_data2.py','tests/test_external_archive_data2.py'),('test_external_archive.py','tests/test_external_archive.py')]:
 raw=(R/'Scripts/StructTrain/TimeLearner'/path).read_bytes();ast.parse(raw,feature_version=(3,10));(D/name).write_bytes(raw)
worker=r'''from pathlib import Path
import sys,os,json,hashlib,importlib.util,unittest,traceback,tempfile,shutil,time,io,contextlib
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
assert not O.exists();O.mkdir();(O/'tmp').mkdir();tempfile.tempdir=str(O/'tmp');before=_source_snapshot(A,q['actor_commit']);lease=data_lease=None;started=time.monotonic()
try:
 for name,digest in q['assets'].items():assert hashlib.sha256((C/name).read_bytes()).hexdigest()==digest
 def module(name,path):
  assert name not in sys.modules;spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
 archive=module('Scripts.StructTrain.TimeLearner.external_archive',C/'external_archive.py')
 modules=[('new_data2','test_external_archive_data2.py'),('legacy_primary','test_external_archive.py')];results={}
 main=Reservations.open_existing(B/'resource-reservations.sqlite3');m=main.inspect();assert m['reserved']['memory_bytes']+q['memory_bytes']<=m['capacity']['memory_bytes']
 assert m['reserved']['disk_bytes']+q['maximum_local_output_bytes']<=m['capacity']['disk_bytes']
 data=archive._data_root(q['data_root']);assert shutil.disk_usage(B).free>=32*1024**3+q['maximum_local_output_bytes'];assert shutil.disk_usage(data).free>=64*1024**3+q['maximum_data_bytes']
 io_pool=Reservations(B/'archive-data2-proof-io-20261201.sqlite3',capacity=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_output_bytes']))
 lease=io_pool.reserve(q['job_id'],[dict(path=str(O),access='write'),dict(path=str(C),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_output_bytes']))
 data_pool=Reservations(B/'archive-data2-proof-volume-20261201.sqlite3',capacity=dict(disk_bytes=q['maximum_data_bytes']),disk_root=data)
 data_lease=data_pool.reserve(q['job_id'],[dict(path=str(data/'archive'),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_data_bytes']))
 write(O/'reservations.json',dict(local=lease,data=data_lease))
 for role,name in modules:
  tests=module('Scripts.StructTrain.TimeLearner.tests.'+name[:-3],C/name);suite=unittest.defaultTestLoader.loadTestsFromModule(tests);expected=suite.countTestCases()
  with(O/(role+'.log')).open('x',encoding='utf-8',buffering=1)as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
  results[role]=dict(testsRun=result.testsRun,expected_tests=expected,failures=len(result.failures),errors=len(result.errors),skipped=[dict(test=t.id(),reason=r)for t,r in result.skipped],log=file_record(O/(role+'.log')))
  write(O/(role+'-tests.json'),results[role]);assert result.wasSuccessful()and result.testsRun==expected
  if role=='new_data2':assert expected==9 and not result.skipped
  else:assert expected==12 and len(result.skipped)==1 and result.skipped[0][0].id().endswith('test_long_historical_reference_and_native_cache_roundtrip')
 from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle
 source=O/'actual-source.bin';source.write_bytes((q['job_id']+'\n').encode()+bytes(range(256))*256);source_record=file_record(source)
 ref=archive.store_data2(source,data);assert archive.store_data2(source,data)==ref;assert archive.resolve(ref,data_root=data).read_bytes()==source.read_bytes()
 packed=O/'packed';create_native_bundle({'actual-source.bin':source},packed,dictionary_bytes=8*1024**2)
 references={}
 for name in ['primary.tar.xz','bundle.json']:
  p=packed/name;references[name]=archive.store_data2(p,data);write(p.with_name(p.name+'.archive.json'),references[name]);p.unlink()
 previous=os.environ.get(archive.DATA_ENV);os.environ[archive.DATA_ENV]=str(data)
 try:restore_native_bundle(packed/'bundle.json',O/'restored')
 finally:
  if previous is None:os.environ.pop(archive.DATA_ENV,None)
  else:os.environ[archive.DATA_ENV]=previous
 assert(O/'restored/actual-source.bin').read_bytes()==source.read_bytes();assert file_record(source)==source_record
 assert _allocated_output_bytes(O)<=q['maximum_local_output_bytes'] and sum(x['bytes']for x in [ref,*references.values()])*2<=q['maximum_data_bytes']
 assert time.monotonic()-started<900 and _source_snapshot(A,q['actor_commit'])==before
 write(O/'actual-Data2-roundtrip.json',dict(marker=file_record(data/'data.root.json'),reference=ref,bundle_references=references,original=file_record(source),restored=file_record(O/'restored/actual-source.bin'),real_CIFS_hardlink_and_full_hash_readback=True,standalone_data_root_without_primary_root=True,scientific_data_deleted=False,new_Native_calls=0))
 write(O/'terminal.json',dict(execution='completed',new_data2_tests=results['new_data2'],legacy_primary_tests=results['legacy_primary'],actual_roundtrip=file_record(O/'actual-Data2-roundtrip.json'),tested_module_sha256=q['assets']['external_archive.py'],source_root_commit=q['source_root_commit'],new_Native_calls=0,unique_scientific_primary_not_yet_published=True,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:
 if data_lease is not None:data_pool.release(data_lease['token'],note='Only finite new proof objects retained; no scientific sources deleted.')
 if lease is not None:io_pool.release(lease['token'],note='Bounded metadata and archive reader proof closed; no Native processes.')
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf-8')
q=dict(kind='timelearner_archive_data2_metadata_and_actual_IO_proof',schema_version=1,job_id=j,unit='timelearner-'+j,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/frozen-cadence-91d2b4f25720-20261201',actor_commit='91d2b4f25720f25c21a8e919597b017febb35465',data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',memory_bytes=1024**3,maximum_local_output_bytes=8*1024**2,maximum_data_bytes=64*1024**2,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),assets={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.name!='worker.py'},source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip())
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8');print(json.dumps(control_dispatch('12',q['base'],j,D,memory=q['memory_bytes'],wall=1200),ensure_ascii=False))
