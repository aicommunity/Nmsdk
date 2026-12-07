import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json
from pathlib import Path
C=Path('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/requests/m40-h1-linux-sdk-20261203-r2')
r={}
for p in C.iterdir():
 if p.is_file()and p.suffix in ['.py','.json']and p.stat().st_size<250000:r[p.name]=p.read_text()
print(json.dumps(r))
'''
r=remote('previous-full-SDK-control-20261204','17',s,timeout=45);D=T/'tl-previous-full-SDK-control-20261204';D.mkdir(exist_ok=True)
for n,v in r.items():(D/n).write_text(v,'utf8')
print(json.dumps({k:len(v)for k,v in r.items()}))
for n,v in r.items():
 if n.endswith('.py'):print(n+'\n'+v[:10500])
