from pathlib import Path
import datetime,hashlib,importlib.util,json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-candidate-cap-tools-win-dp6'));sys.dont_write_bytecode=True
p=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert hashlib.sha256(p.read_bytes()).hexdigest()=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();c=b/'controls/cap8-readonly-audit16-dx11';r={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'control':str(c),'files':{},'owners':[],'cap24_started':(b/'jobs/classic-n0-length4-cap24-dp17').exists()}
for n in ['owner.json','terminal.json','exception.json','audit-process-result.json','original-case/full-primary-audit-exception.json','audit-process/resource-preflight.json','audit-process/limits-after.json']:
 p=c/n
 if p.is_file():r['files'][n]=json.loads(p.read_bytes())
if(c/'owner.json').is_file():r['supervisor_live']=live(api,k,json.loads((c/'owner.json').read_bytes()))
for p in(c/'audit-process').rglob('owned-process.json'):
 o=json.loads(p.read_bytes());r['owners'].append(dict(owner=o,live=live(api,k,o)))
for name in ['supervisor.stdout','supervisor.stderr']:
 p=c/name
 if p.is_file():r[name]=p.read_text(errors='replace')[-6000:]
print(json.dumps(r))
