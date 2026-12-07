import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
j='M40-following-burst-fixture-replacement-build-20261204-r1'
s='''import json,subprocess
from pathlib import Path
j=JOB;O=Path('/media/user/Data/TimeLearnerRefactor/readbacks')/j;N=Path('/home/user/TimeLearnerCadenceOutputs')/j
r=dict(parent=subprocess.run(['systemctl','--user','show','tl-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result'],capture_output=True,text=True).stdout)
for n in ['terminal.json','failure.json']:
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
if 'failure.json'in r:
 for p in N.glob('*.log'):r[p.name]=p.read_text(errors='replace')[-2500:]
print(json.dumps(r))
'''.replace('JOB',repr(j))
r=remote('following-burst-replacement-build-check-20261204','17',s,timeout=45);(T/'tl-following-burst-replacement-build-check-20261204.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
