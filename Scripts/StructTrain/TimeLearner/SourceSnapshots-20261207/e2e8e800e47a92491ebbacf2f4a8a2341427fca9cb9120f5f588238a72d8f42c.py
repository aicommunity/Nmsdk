from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-repeat-win-ea9';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();r=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs={})
for name in ['physical-repeat-actual-source-metadata-tests-ea10','Classic-cap8-baseline-midgap-confirmation-ea4','Classic-cap8-native-conversion-after-cap24-dz21','Classic-cap8-native-repeat-after-confirmation-ea13','Classic-cap8-frozen-third-and-grid-after-repeat-ea19','Classic-cap24-primary-DATA-and-conversion-after-cap8-ec3','Classic-cap24-baseline-midgap-confirmation-ec5','Classic-cap24-native-repeat-after-confirmation-ec11']:
 c=b/'controls'/name;v=dict(files={},owners=[])
 for n in ['owner.json','terminal.json','exception.json','test-result.json','process-result.json','waiting.json']:
  if(c/n).is_file():v['files'][n]=json.loads((c/n).read_bytes())
 if(c/'owner.json').is_file():v['owner_live']=live(api,k,json.loads((c/'owner.json').read_bytes()))
 for p in(c/'process').rglob('owned-process.json'):
  q=json.loads(p.read_bytes());v['owners'].append(dict(owner=q,live=live(api,k,q)))
 r['jobs'][name]=v
print(json.dumps(r))
