from pathlib import Path
import json,datetime,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();c=b/'controls/windows-large-Branch-primary-after-eight-di44';r={'observed_host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'task':task('TimeLearner-Windows-large-Branch-primary-after-eight-di44'),'files':{}}
for n in ('owner.json','terminal.json','exception.json'):
 p=c/n
 if p.exists():
  d=json.loads(p.read_bytes());r['files'][n]=d
  if n=='owner.json':r['owner_live']=live(api,k,d)
print(json.dumps(r))