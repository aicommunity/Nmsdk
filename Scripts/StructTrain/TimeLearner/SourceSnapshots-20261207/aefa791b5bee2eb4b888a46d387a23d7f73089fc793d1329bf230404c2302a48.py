import sys,os,json,concurrent.futures
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,shutil,subprocess
from pathlib import Path
p=Path('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2');B=Path('/media/user/Data/TimeLearnerRefactor');r=dict(SDK_children=[x.name for x in p.iterdir()],matching_controls=[x.name for x in (B/'requests').iterdir()if 'h1' in x.name.lower()],home_free=shutil.disk_usage('/home/user').free)
cache={}
for line in (p/'build/CMakeCache.txt').read_text().splitlines():
 if ':' in line and '=' in line and not line.startswith(('#','//')):
  k,v=line.split('=',1);name=k.split(':')[0]
  if name.startswith(('CMAKE_COMMAND','CMAKE_MAKE_PROGRAM','CMAKE_CXX_COMPILER','CMAKE_BUILD_TYPE','CMAKE_TOOLCHAIN_FILE','NMSDK_','WITH_','BUILD_TEST','USE_')):cache[name]=v
r['cache']=cache
print(json.dumps(r))
'''
r=remote('routing-new-SDK-recipe-20261204','17',s,timeout=50);(T/'tl-routing-new-SDK-recipe-20261204.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
