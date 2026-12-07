from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-two-sweep-recognition-worker-win-aq6'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import task,_kernel,live
api,k=_kernel();name='windows-two-sweep-recognition-at29';r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),task=task('TimeLearner-'+name),controls={},phases={})
c=b/'controls'/name
for leaf in ('queue-owner.json','queue-state.json','queue-terminal.json','queue-exception.json','dispatch.json'):
 p=c/leaf
 if p.is_file() and p.stat().st_size<256000:r['controls'][leaf]=json.loads(p.read_bytes())
if 'queue-owner.json'in r['controls']:
 try:r['owner_kernel_live']=live(api,k,r['controls']['queue-owner.json'])
 except OSError as e:r['owner_observation_error']=dict(type=type(e).__name__,winerror=e.winerror,reason=str(e))
o=b/'jobs'/name
for p in sorted(o.iterdir()) if o.is_dir()else []:
 if p.is_dir():
  v={}
  for leaf in ('controller-result.json','validation/result.json','process/owned-process.json','process/process-result.json','terminal.json','exception.json'):
   q=p/leaf
   if q.is_file()and q.stat().st_size<256000:v[leaf]=json.loads(q.read_bytes())
  owner=v.get('process/owned-process.json')
  if owner:
   try:v['owner_kernel_live']=live(api,k,owner)
   except OSError as e:v['owner_observation_error']=dict(type=type(e).__name__,winerror=e.winerror,reason=str(e))
  r['phases'][p.name]=v
for role in ('baseline','threshold'):
 p=b/'jobs'/(name+'-'+role);r[role+'_observations']=len(list((p/'native').glob('trial-*.json')))
 for leaf in ('process/owned-process.json','process/process-result.json'):
  q=p/leaf
  if q.is_file()and q.stat().st_size<256000:
   v=json.loads(q.read_bytes());r[role+'/'+leaf]=v
   if leaf.endswith('owned-process.json'):
    try:r[role+'_kernel_live']=live(api,k,v)
    except OSError as e:r[role+'_observation_error']=dict(type=type(e).__name__,winerror=e.winerror,reason=str(e))
print(json.dumps(r,allow_nan=False))
