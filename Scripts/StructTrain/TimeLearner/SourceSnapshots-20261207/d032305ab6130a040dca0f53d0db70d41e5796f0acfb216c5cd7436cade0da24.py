from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();c=b/'controls/windows-large-Branch-DATA3-local-import-di12'
r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),queue_task=task('TimeLearner-Windows-large-Branch-DATA3-local-import-di12'),queue={},phases={},owners=[])
for n in ('queue-owner.json','state.json','native43-admission.json','source-binding.json','terminal.json','exception.json'):
    p=c/n
    if p.exists():
        d=json.loads(p.read_bytes());r['queue'][n]=d
        if n=='queue-owner.json':r['queue_owner_live']=live(api,k,d)
for name in ('windows-large-Branch-DATA2-local-identity-di12','windows-large-Branch-DATA3-fixed-threshold-di12'):
    out=b/'jobs'/name;row={}
    if out.exists():
        for n in ('terminal.json','exception.json','process-result.json'):
            p=out/n
            if p.exists():row[n]=json.loads(p.read_bytes())
        for p in out.rglob('owned-process.json'):
            d=json.loads(p.read_bytes());r['owners'].append(dict(path=str(p),owner=d,live=live(api,k,d)))
    r['phases'][name]=row
print(json.dumps(r))
