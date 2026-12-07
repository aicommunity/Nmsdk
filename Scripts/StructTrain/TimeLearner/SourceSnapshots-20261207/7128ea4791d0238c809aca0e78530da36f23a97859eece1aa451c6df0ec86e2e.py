from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();r={'observed_host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scopes':{}}
for name,taskname in [('terminal-search-summary9-proof-dj11','TimeLearner-Terminal-search-summary9-proof-dj11'),('classic-policy4-recognition-baseline-dj10','TimeLearner-Classic-policy4-recognition-baseline-dj10')]:
 c=b/'controls'/name;row={'files':{},'owners':[],'task':task(taskname)}
 for n in ('owner.json','supervisor-owner.json','terminal.json','exception.json','supervisor-exception.json','unit-checks.json','process-result.json','prepared-baseline.json'):
  p=c/n
  if p.is_file():
   d=json.loads(p.read_bytes());row['files'][n]=d
   if n in ('owner.json','supervisor-owner.json'):row[n+'_live']=live(api,k,d)
 for p in c.glob('process/owned-process.json'):
  d=json.loads(p.read_bytes());row['owners'].append(dict(owner=d,live=live(api,k,d)))
 r['scopes'][name]=row
for name in ('classic-policy4-data2-identity-dj10','classic-policy4-data2-baseline8-dj10'):
 out=b/'jobs'/name;row={'files':{},'owners':[],'observations':len(list((out/'native').glob('trial-*.json')))}
 for n in ('terminal.json','exception.json','process-result.json'):
  p=out/n
  if p.is_file():row['files'][n]=json.loads(p.read_bytes())
 for p in out.rglob('owned-process.json'):
  d=json.loads(p.read_bytes());row['owners'].append(dict(owner=d,live=live(api,k,d)))
 r['scopes'][name]=row
p=b/'controls/terminal-search-summary9-proof-dj11/analysis-readback.json'
if p.exists():r['summary_readback']=json.loads(p.read_bytes())
print(json.dumps(r))