from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();c=b/'controls/windows-large-Branch-frozen-eight-di34';out=b/'jobs/windows-large-branch-data3-eight-di34';r={'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':{},'owners':[],'task':task('TimeLearner-Windows-large-Branch-frozen-eight-di34')}
for name in ('queue-owner.json','prepared.json','terminal.json','exception.json'):
 p=c/name
 if p.is_file():
  d=json.loads(p.read_bytes());r['files'][name]=d
  if name=='queue-owner.json':r['queue_owner_live']=live(api,k,d)
for name in ('terminal.json','exception.json','process-result.json'):
 p=out/name
 if p.is_file():r['files']['evaluation/'+name]=json.loads(p.read_bytes())
for p in out.rglob('owned-process.json'):
 d=json.loads(p.read_bytes());r['owners'].append({'path':str(p),'owner':d,'live':live(api,k,d)})
r['observation_files']=[{'name':p.name,'bytes':p.stat().st_size}for p in (out/'native').glob('trial-*.json')]
print(json.dumps(r))
