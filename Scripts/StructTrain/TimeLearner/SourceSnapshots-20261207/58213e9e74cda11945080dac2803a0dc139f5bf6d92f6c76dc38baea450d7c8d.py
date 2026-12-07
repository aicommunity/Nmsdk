from pathlib import Path
import datetime,hashlib,importlib.util,json,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'));sys.dont_write_bytecode=True
p=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert hashlib.sha256(p.read_bytes()).hexdigest()=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();c=b/'controls/Classic-third-pulse-figures-do13';r=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={},owned=[],PNG_files=len(list((c/'cache').glob('*.png'))))
try:
 for leaf in ['owner.json','exception.json','render-exception.json','terminal.json','render-process-result.json','report-result.json']:
  p=c/leaf
  if p.is_file():r['files'][leaf]=json.loads(p.read_bytes())
 if 'owner.json'in r['files']:r['owner_live']=live(api,k,r['files']['owner.json'])
 for p in c.rglob('owned-process.json'):
  d=json.loads(p.read_bytes());r['owned'].append(dict(owner=d,live=live(api,k,d)))
 print(json.dumps(r))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc())))
