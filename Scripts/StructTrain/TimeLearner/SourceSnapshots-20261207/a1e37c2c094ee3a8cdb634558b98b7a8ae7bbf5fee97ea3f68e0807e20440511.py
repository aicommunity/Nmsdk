import sys,os,json,concurrent.futures
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
scripts={'17':'''import json
from pathlib import Path
p=Path('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2');r={name:[x.name for x in (p/name).iterdir()]for name in ['requests','readbacks']}
print(json.dumps(r))
''','4':'''import json,subprocess,shutil
r={}
for label,cmd in [('cmake',['cmake','--version']),('compiler',['c++','--version']),('qt',['pkg-config','--modversion','Qt5Core']),('opencv',['pkg-config','--modversion','opencv4'])]:
 p=subprocess.run(cmd,capture_output=True,text=True);r[label]=dict(rc=p.returncode,text=(p.stdout+p.stderr)[:400])
r['make']=shutil.which('make');print(json.dumps(r))
'''}
def run(item):
 ip,s=item;r=remote('routing-build-recipe-details-'+ip+'-20261204',ip,s,timeout=45);(T/('tl-routing-build-recipe-details-'+ip+'-20261204.json')).write_text(json.dumps(r,indent=2),'utf8');return dict(ip=ip,result=r)
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for r in ex.map(run,scripts.items()):print(json.dumps(r))
