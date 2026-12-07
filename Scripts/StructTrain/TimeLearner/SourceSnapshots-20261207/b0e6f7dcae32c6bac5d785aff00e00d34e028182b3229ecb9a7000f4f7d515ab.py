from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
cfg=[('12','/home/user/Nmsdk-experiments','Jump12-L8-real-confirmation-and-frozen-Test16-20261203-r1','python3'),('17','/media/user/Data/TimeLearnerRefactor','M40-inhibition-Classic-Ns-Gen-nextseg-20261203-r1','python3'),('14','C:/Projects/TimeLearnerWorker','win14-inhibition-branchns-nextseg-recognition-20261203-r2','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),('8','D:/Projects/TimeLearnerWorker','win8-inhibition-branchrs-both-recognition-20261203-r2','C:/Python313/python.exe -X utf8')]
s='''from pathlib import Path
import json,datetime
B=Path(BASE);j=JOB;O=B/('jobs'if WINDOWS else'readbacks')/j;r={}
for P in (O,B/'controls'/j):
 for n in ('terminal.json','failure.json','progress.json','frozen-test-result.json','confirmation-result.json'):
  p=P/n
  if p.is_file():r[str(p)]=json.loads(p.read_bytes())
parents=[O]
if JOB.startswith('M40'):parents.append(Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203')/j)
for P in parents:
 if P.exists():
  natives=[n for n in P.rglob('native')if n.is_dir()]
  r[str(P)+'/native_counts']=[dict(directory=str(n),trials=len(list(n.glob('trial-*.json'))),train_trials=len(list(n.glob('train_trial_*.json'))),last_files=[dict(name=p.name,size=p.stat().st_size,mtime=p.stat().st_mtime)for p in sorted(n.glob('*.json'),key=lambda p:p.stat().st_mtime)[-3:]])for n in natives]
print(json.dumps(r))
'''
def one(c):
 ip,b,j,py=c;src=s.replace('BASE',repr(b)).replace('JOB',repr(j)).replace('WINDOWS',repr(ip in('8','14')));r=remote('accepted-tick-'+ip,ip,src,py=py);(T/('tl-accepted-tick-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2),'utf8')
 brief={}
 for k,v in r.items():
  if k.endswith('terminal.json')and'baselines'in v:brief[k]=dict(execution=v['execution'],tests={kk:vv['counts']for kk,vv in v['tests'].items()},proposals={kk:vv['status']for kk,vv in v['proposals'].items()})
  else:brief[k]=v
 return ip,brief
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfg]):
  try:print(json.dumps(f.result())[:6000])
  except Exception as e:print(repr(e))
