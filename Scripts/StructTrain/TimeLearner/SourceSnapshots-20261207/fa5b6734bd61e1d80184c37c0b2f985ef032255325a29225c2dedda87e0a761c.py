from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
linux=r'''from pathlib import Path
import json,subprocess,datetime
B=Path(CONFIG['base']);r=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for j in CONFIG['jobs']:
 O=B/'readbacks'/j;v={}
 for n in ['terminal.json','failure.json','progress.json','owner.json']:
  p=O/n
  if p.is_file():v[n]=json.loads(p.read_bytes())
 v['unit']=subprocess.check_output(['systemctl','--user','show','tl-'+j,'-p','MainPID','-p','ActiveState'],text=True);r[j]=v
print(json.dumps(r))
'''
windows=r'''from pathlib import Path
import json,datetime
B=Path(CONFIG['base']);r=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for j in CONFIG['jobs']:
 O=B/'jobs'/j;v={}
 for n in ['terminal.json','failure.json','progress.json']:
  p=O/n
  if p.is_file():v[n]=json.loads(p.read_bytes())
 r[j]=v
print(json.dumps(r))
'''
cfg=[('17','python3','/media/user/Data/TimeLearnerRefactor',['M40-inhibition-Branch-Ns-Gen-off-20261203-r1']),('12','python3','/home/user/Nmsdk-experiments',['Jump12-inhibition-Classic-Ns-Gen-off-20261203-r1']),('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8','C:/Projects/TimeLearnerWorker',['win14-inhibition-classicrs-segei-recognition-20261203-r1','win14-inhibition-classicrs-segei-complete-primary-20261203-r1']),('8','C:/Python313/python.exe -X utf8','D:/Projects/TimeLearnerWorker',['win8-inhibition-branchrs-preinh-both-recognition-20261203-r1'])]
def one(c):
 ip,py,b,jobs=c;s=linux if ip in ('17','12')else windows;r=remote('user-plan-current-status-'+ip,ip,'CONFIG='+repr(dict(base=b,jobs=jobs))+'\n'+s,py=py);(T/('tl-user-plan-status-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2)+'\n','utf8')
 brief={}
 for j,v in r.items():
  if not isinstance(v,dict):continue
  term=v.get('terminal.json',{});brief[j]=dict(unit=v.get('unit'),progress=v.get('progress.json'),failure=v.get('failure.json'),terminal={k:x for k,x in term.items()if k in ['execution','validity','tests','members','expanded_bytes','compressed_bytes','all_native_groups_closed']})
 return dict(ip=ip,records=brief)
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfg]):
  try:print(json.dumps(f.result())[:4200],flush=True)
  except Exception as e:print(json.dumps(dict(error=repr(e))),flush=True)
