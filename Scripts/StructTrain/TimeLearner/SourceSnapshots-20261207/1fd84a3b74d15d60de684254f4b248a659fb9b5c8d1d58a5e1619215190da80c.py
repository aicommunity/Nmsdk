from pathlib import Path
import datetime,importlib.util,json,sys
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-candidate-cap-tools-win-dp6';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
p=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert file_record(p)['sha256']=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';n='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';sp=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(sp);sys.modules[n]=m;sp.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();c=b/'controls/Classic-cap8-physical-projection-dz13';o=b/'jobs'/c.name;r=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),job=c.name,files={},owners=[])
for p in [c/'owner.json',c/'terminal.json',c/'exception.json',c/'process-result.json',o/'projection-result.json',o/'physical-projection.json']:
 if p.is_file():r['files'][str(p.relative_to(b))]=json.loads(p.read_bytes())
for p in(c/'process').rglob('owned-process.json'):
 v=json.loads(p.read_bytes());r['owners'].append(dict(owner=v,live=live(api,k,v)))
if(c/'owner.json').is_file():r['supervisor_live']=live(api,k,json.loads((c/'owner.json').read_bytes()))
for p in [c/'stderr.log',c/'process/stderr.log',c/'process/stdout.log']:
 if p.is_file():r['files'][str(p.relative_to(b))]=p.read_text(errors='replace')[-1800:]
print(json.dumps(r))
