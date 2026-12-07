from pathlib import Path
import json,datetime,sys
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();c=b/'controls/classic-policy4-primary-audit-dj2';r={'observed_host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'task':task('TimeLearner-Classic-policy4-primary-audit-dj2'),'files':{},'owners':[]}
for n in ('supervisor-owner.json','state.json','restoration.json','analysis-result.json','terminal.json','analysis-exception.json','supervisor-exception.json','process-result.json'):
 p=c/n
 if p.is_file():
  d=json.loads(p.read_bytes());r['files'][n]=d
  if n=='supervisor-owner.json':r['supervisor_live']=live(api,k,d)
for p in c.glob('process/owned-process.json'):
 d=json.loads(p.read_bytes());r['owners'].append(dict(owner=d,live=live(api,k,d)))
print(json.dumps(r))