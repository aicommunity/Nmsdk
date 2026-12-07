from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import subprocess,json,sys,importlib.util,shutil
r={'python':sys.version,'operators':[],'plotting':[],'local':[]}
for root in ROOTS:
 p=Path(root)
 if p.is_dir():
  for d in p.iterdir():
   if d.is_dir()and('4b1b84' in d.name or 'signal' in d.name):
    q=subprocess.run(['git','-C',str(d),'rev-parse','HEAD'],capture_output=True,text=True);r['operators'].append({'path':str(d),'head':q.stdout.strip(),'rc':q.returncode})
for root in ('/home/user/Nmsdk-tools','/home/user/TimeLearnerTools'):
 p=Path(root)
 if p.is_dir():r['plotting'] +=[str(x)for x in p.glob('*/venv/lib/python*/site-packages')if(x/'matplotlib').is_dir()]
for root in ('/home/user/TimeLearnerCadenceOutputs','/home/user/Nmsdk-experiments'):
 p=Path(root)
 if p.is_dir():r['local'].append({'path':str(p),'free':shutil.disk_usage(p).free,'device':p.stat().st_dev})
print(json.dumps(r))
'''
for ip,roots in [('17',['/media/user/Data/TimeLearnerRefactor/operators','/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators']),('12',['/home/user/Nmsdk-experiments/operators'])]:
 r=remote('recognition-reader-host-'+ip,ip,'ROOTS='+repr(roots)+'\n'+s);(T/('tl-recognition-reader-host-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(dict(ip=ip,**r)))
