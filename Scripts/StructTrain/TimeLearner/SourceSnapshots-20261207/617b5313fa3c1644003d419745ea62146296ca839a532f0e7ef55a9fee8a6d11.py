from pathlib import Path
import datetime,hashlib,importlib.util,json,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-candidate-cap-tools-win-dp6'));sys.dont_write_bytecode=True
p=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert hashlib.sha256(p.read_bytes()).hexdigest()=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();c=b/'controls/Classic-candidate-cap-pair-dp13';r=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),controls={},jobs={},owned_analysis=[])
try:
 for leaf in ['owner.json','terminal.json','exception.json','tests-result.json','tests-process-result.json','cap8-starting.json','cap8-completed.json','cap24-starting.json','cap24-completed.json']:
  p=c/leaf
  if p.is_file():
   d=json.loads(p.read_bytes());r['controls'][leaf]=d
   if leaf=='owner.json':r['owner_live']=live(api,k,d)
 for p in c.rglob('owned-process.json'):
  o=json.loads(p.read_bytes());r['owned_analysis'].append(dict(owner=o,live=live(api,k,o)))
 for cap in [8,24]:
  job=b/'jobs'/('classic-n0-length4-cap'+str(cap)+'-dp13');row=dict(exists=job.exists(),owners=[],files={})
  for p in job.rglob('owned-process.json'):
   o=json.loads(p.read_bytes());row['owners'].append(dict(owner=o,live=live(api,k,o)))
  for leaf in ['terminal.json','exception.json','preflight-accepted.json','cold-start-comparison.json']:
   p=job/leaf
   if p.is_file():row['files'][leaf]=json.loads(p.read_bytes())
  r['jobs'][str(cap)]=row
 print(json.dumps(r))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc())))
