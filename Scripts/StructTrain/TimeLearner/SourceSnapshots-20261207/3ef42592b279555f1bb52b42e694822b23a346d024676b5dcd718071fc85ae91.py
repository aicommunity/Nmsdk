from pathlib import Path
import datetime,hashlib,importlib.util,json,shutil,sys
b=Path('C:/Projects/TimeLearnerWorker')
sys.path.insert(0,str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'));sys.dont_write_bytecode=True
observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py'
assert hashlib.sha256(observer.read_bytes()).hexdigest()=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476'
name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';spec=importlib.util.spec_from_file_location(name,observer);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();r=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),controls={},jobs={})
for name in ['dimension-lifecycle-native-dn31','classic-third-pulse-sensitivity-dn32']:
 c=b/'controls'/name;row=dict(files={})
 for leaf in ['owner.json','terminal.json','exception.json','declared-inventory.json','waiting.json']:
  p=c/leaf
  if p.is_file():
   d=json.loads(p.read_bytes())
   if leaf=='declared-inventory.json':d={'source':d['source'],'declared_tests':len(d['expected_test_ids']),'expected_test_ids':d['expected_test_ids']}
   row['files'][leaf]=d
   if leaf=='owner.json':row['owner_live']=live(api,k,d)
 r['controls'][name]=row
for name in ['native-dimension-lifecycle-closure-dn31','classic-policy4-third-pulse-eight-dn32']:
 c=b/'jobs'/name;row=dict(exists=c.exists(),owners=[],files={},log_tails={})
 for leaf in ['terminal.json','exception.json','gate-result.json']:
  p=c/leaf
  if p.is_file():row['files'][leaf]=json.loads(p.read_bytes())
 for p in c.rglob('owned-process.json'):
  d=json.loads(p.read_bytes());row['owners'].append(dict(path=str(p),owner=d,live=live(api,k,d)))
 for p in [c/'native-gate/process/stdout.log',c/'native-gate/process/stderr.log']:
  if p.is_file():
   with p.open('rb')as f:f.seek(max(0,p.stat().st_size-2200));row['log_tails'][p.name]=f.read().decode(errors='replace')
 row['top_files']=[p.name for p in c.glob('*')if p.is_file()]
 r['jobs'][name]=row
print(json.dumps(r))
