from pathlib import Path
import datetime,importlib.util,json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-candidate-cap-tools-win-dp6'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
p=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';n='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';sp=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(sp);sys.modules[n]=m;sp.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();r=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs={})
for name in ['Classic-cap8-physical-projection-dz13','Classic-cap8-native-conversion-after-cap24-dz21','Classic-cap8-baseline-midgap-confirmation-ea4']:
 c=b/'controls'/name;v=dict(exists=c.exists(),files={},owners=[])
 for n in ['owner.json','terminal.json','exception.json','waiting.json','native-conversion-starting.json','process-result.json']:
  if(c/n).is_file():v['files'][n]=json.loads((c/n).read_bytes())
 if(c/'owner.json').is_file():v['owner_live']=live(api,k,json.loads((c/'owner.json').read_bytes()))
 for p in(c/'process').rglob('owned-process.json'):
  q=json.loads(p.read_bytes());v['owners'].append(dict(owner=q,live=live(api,k,q)))
 r['jobs'][name]=v
print(json.dumps(r))
