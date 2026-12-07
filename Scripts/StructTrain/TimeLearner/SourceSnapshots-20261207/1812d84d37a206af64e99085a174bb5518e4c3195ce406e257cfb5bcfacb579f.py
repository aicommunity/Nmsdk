import sys,os,json,concurrent.futures
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
scripts={
'17':'''import json,subprocess
from pathlib import Path
j='M40-legacy-growth-routing-original-reproduction-20261204-r1';O=Path('/media/user/Data/TimeLearnerRefactor/readbacks')/j
r=dict(parent=subprocess.run(['systemctl','--user','show','tl-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result'],capture_output=True,text=True).stdout)
for n in ['terminal.json','failure.json','final-closure.json']:
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
p=O/'worker.log'
if p.exists():r['log_tail']=p.read_text(errors='replace')[-2500:]
B=Path('/media/user/Data/TimeLearnerRefactor/requests');r['SDK_controls']=[x.name for x in B.iterdir()if any(k in x.name.lower()for k in ['sdk','h1-ownership'])][-20:]
print(json.dumps(r))
''',
'4':'''import json
from pathlib import Path
r={}
for name in ['Nmsdk-builds','Nmsdk-experiments','Nmsdk-tools']:
 p=Path('/home/user')/name
 if p.exists():r[name]={x.name:[v.name for v in x.iterdir()][:15] if x.is_dir()else None for x in p.iterdir()}
print(json.dumps(r))
'''}
def run(item):
 ip,s=item
 r=remote('routing-detailed-'+ip+'-20261204',ip,s,timeout=50);(T/('tl-routing-detailed-'+ip+'-20261204.json')).write_text(json.dumps(r,indent=2),'utf8');return dict(ip=ip,details=r)
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for r in ex.map(run,scripts.items()):print(json.dumps(r))
