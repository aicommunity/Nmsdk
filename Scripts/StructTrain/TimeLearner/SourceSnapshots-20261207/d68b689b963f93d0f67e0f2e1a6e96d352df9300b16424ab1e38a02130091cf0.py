from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
s=r'''
from pathlib import Path
import json,datetime,hashlib,os
B=Path('D:/Projects/TimeLearnerWorker');job='classic-rs-quarter20k-group18000-cold-win8-20261202'
roots=[B/'controls'/job,B/'jobs'/job/'train'];out={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'job':job,'directories':{},'files':{}}
names={'startup-failure.json','result.json','execution.json','process-result.json','owner.json','failure.json','native-train-state.json','training-summary.json','physical-audit.json','model.json','limits-readback.json'}
for root in roots:
 for directory,dirs,files in os.walk(root):
  p=Path(directory);depth=len(p.relative_to(root).parts)
  if '.git'in dirs:dirs.remove('.git')
  if depth>=5:dirs[:]=[]
  if depth<=2:out['directories'][str(p)]=files[:35]+[d+'/' for d in dirs[:20]]
  for name in files:
   if name not in names and not (name.endswith('.stderr') or name.endswith('.stdout')):continue
   f=p/name;size=f.stat().st_size
   if size>262144:out['files'][str(f)]={'size':size,'not_read':True};continue
   b=f.read_bytes();v=json.loads(b) if name.endswith('.json') else b.decode('utf8',errors='replace')[-2500:]
   out['files'][str(f)]={'size':len(b),'sha256':hashlib.sha256(b).hexdigest(),'value':v}
N=B/'jobs'/job/'train'/'native';out['native_summary']={'trial_jsons':len(list(N.glob('train_stopped_trial_*.json'))),'trial_csvs':len(list(N.glob('train_stopped_trial_*.csv'))),'final_files':{n:(N/n).stat().st_size if (N/n).is_file() else None for n in ['execution.json','model.json','model.data','training-summary.json','initial-state.json']}}
for n in ['stderr.log','stdout.log']:
 f=B/'jobs'/job/'train'/'process'/n
 if f.is_file():
  with f.open('rb') as h:h.seek(max(0,f.stat().st_size-8192));b=h.read()
  out[n]={'bytes':f.stat().st_size,'tail':b.decode('utf8',errors='replace')}
print(json.dumps(out))
'''
d=remote('win8-closed-Train-detail-20261202','8',s,py='C:/Python313/python.exe',timeout=50)
(T/'tl-win8-closed-Train-detail-20261202.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({k:v for k,v in d.items() if k not in ['directories','files']},ensure_ascii=False))
