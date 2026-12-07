from pathlib import Path
import hashlib,json,os,sys,traceback,unittest
c=Path(sys.argv[1]);source=c/'source';sys.path.insert(0,str(source));sys.dont_write_bytecode=True;os.environ['PYTHONPATH']=str(source);os.environ['PYTHONDONTWRITEBYTECODE']='1';os.environ['TIMELEARNER_FROZEN_TRIAL_DIR']=str(c/'native-fixtures')
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 request=json.loads((c/'request.json').read_bytes());manifest=json.loads((c/'source-snapshot.json').read_bytes())
 def verify():
  for name,r in manifest['files'].items():
   raw=(source/name).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'],name
  assert {p.relative_to(source).as_posix()for p in source.rglob('*')if p.is_file()}==set(manifest['files'])
 verify();suite=unittest.defaultTestLoader.loadTestsFromNames(request['python_tests'])
 with(c/'tests.log').open('x',encoding='utf-8')as log:r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
 checks=dict(testsRun=r.testsRun,failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped),successful=r.wasSuccessful());write(c/'unit-checks.json',checks)
 loaded={}
 for name,module in tuple(sys.modules.items()):
  file=getattr(module,'__file__',None)
  if name.startswith('Scripts.StructTrain.TimeLearner')and file:
   path=Path(file).resolve();assert path.is_relative_to(source.resolve()),'Python_module_escaped_source_snapshot:'+name
   loaded[name]=dict(path=path.relative_to(source).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
 write(c/'loaded-analysis-modules.json',loaded);verify();assert r.testsRun==request['expected_python_cases']and r.wasSuccessful()and not r.skipped
 write(c/'metadata-terminal.json',dict(tests=checks,source_commit=manifest['root_commit'],full_source_snapshot_bytes_verified=True,source_unchanged=True,scientific_verdict=None))
except BaseException as e:write(c/'metadata-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
