from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
linux=r'''from pathlib import Path
import json,subprocess,datetime
r={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
for j in CONFIG['jobs']:
 O=Path(CONFIG['base'])/'readbacks'/j;v={}
 for n in ('terminal.json','failure.json','progress.json'):
  p=O/n
  if p.is_file():v[n]=json.loads(p.read_bytes())
 v['unit']=subprocess.check_output(['systemctl','--user','show','tl-'+j,'-p','MainPID','-p','ActiveState'],text=True)
 if CONFIG.get('primary'):
  p=Path(CONFIG['primary'])/j/'train/native/execution.json'
  if p.is_file():
   e=json.loads(p.read_bytes());v['Native_training_execution']={k:x for k,x in e.items()if k in ('execution','validity','training_outcome','completed_boundary','model_revision','termination_reason','stop_reason','training_status')};v['execution_keys']=list(e)
 r[j]=v
print(json.dumps(r))
'''
windows=r'''from pathlib import Path
import json,datetime
r={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
for j in CONFIG['jobs']:
 O=Path(CONFIG['base'])/'jobs'/j;v={}
 for n in ('terminal.json','failure.json','progress.json'):
  p=O/n
  if p.is_file():v[n]=json.loads(p.read_bytes())
 r[j]=v
print(json.dumps(r))
'''
configs=[
 ('17','python3',dict(base='/media/user/Data/TimeLearnerRefactor',primary='/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203',jobs=['M40-inhibition-Branch-Ns-Gen-off-20261203-r1'])),
 ('12','python3',dict(base='/home/user/Nmsdk-experiments',primary='/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/Jump12-structural-inhibition-H1-20261203',jobs=['Jump12-inhibition-Classic-Ns-Gen-off-20261203-r1','Jump12-inhibition-Classic-Rs-Gen-off-20261203-r1'])),
 ('4','python3',dict(base='/home/user/Nmsdk-experiments',jobs=['Worker4-ClassicNs-Both-independent16-gallery32-20261203-r1'])),
 ('8','C:/Python313/python.exe -X utf8',dict(base='D:/Projects/TimeLearnerWorker',jobs=['win8-inhibition-branchrs-preinh-both-recognition-20261203-r1']))
]
def small(v):
 if not isinstance(v,dict):return v
 out={}
 for k,x in v.items():
  if k in ('UTC','unit','failure.json','progress.json','Native_training_execution','execution_keys'):out[k]=x
  elif k=='terminal.json':
   out[k]={a:b for a,b in x.items()if a in ('execution','validity','result','tests','members','all_Native_groups_closed','all_native_groups_closed','observations','figure_sets','cache','independent_observations','full_native_Train_audit_passed')}
  else:out[k]=small(x)
 return out
def one(c):
 ip,py,q=c;s=windows if ip=='8'else linux
 r=remote('answer-status-'+ip,ip,'CONFIG='+repr(q)+'\n'+s,py=py,timeout=55)
 (T/('tl-answer-status-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2)+'\n','utf8')
 return {'ip':ip,'records':small(r)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in configs]):
  try:print(json.dumps(f.result()),flush=True)
  except Exception as e:print(json.dumps({'error':repr(e)}),flush=True)
