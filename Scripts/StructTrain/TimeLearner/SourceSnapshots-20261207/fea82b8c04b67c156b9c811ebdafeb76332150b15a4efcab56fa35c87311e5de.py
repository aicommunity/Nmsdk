from pathlib import Path
import json,os,sys,datetime
windows=os.name=='nt';b=Path('C:/Projects/TimeLearnerWorker')if windows else Path('/media/user/Data/TimeLearnerRefactor');source=b/('source-physical-threshold-DATA3-sdk43-win-dg21'if windows else'source-physical-threshold-DATA3-m40-cc46');sys.path.insert(0,str(source));sys.dont_write_bytecode=True
c=b/('controls'if windows else'requests')/'DATA3-representation-production-di17'
r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files={})
for n in ('owner.json','terminal.json','exception.json','test-result.json','descriptor.json'):
    p=c/n
    if p.exists():r['files'][n]=json.loads(p.read_bytes())
if windows:
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
    api,k=_kernel();r['task']=task('TimeLearner-DATA3-representation-production-di17')
    if'owner.json'in r['files']:r['owner_live']=live(api,k,r['files']['owner.json'])
else:
    from Scripts.StructTrain.TimeLearner.owned_native_job import _same_process
    if'owner.json'in r['files']:r['owner_live']=_same_process(r['files']['owner.json'])
p=c/'tests.log'
if p.exists():r['log_tail']=p.read_text(errors='replace')[-3500:]
print(json.dumps(r))
