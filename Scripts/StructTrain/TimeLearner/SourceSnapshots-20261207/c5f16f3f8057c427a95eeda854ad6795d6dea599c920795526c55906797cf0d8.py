from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');rows=[]
for d in B.iterdir():
 if d.is_dir()and any(w in d.name.lower()for w in ['linux-window2','window2-build']):
  p=d/'CMakeCache.txt';rows.append(dict(path=str(d),cache=p.is_file(),values={line.split('=',1)[0]:line.split('=',1)[1]for line in p.read_text(errors='replace').splitlines()if line.startswith(('CMAKE_HOME_DIRECTORY:','CMAKE_COMMAND:','CMAKE_CXX_COMPILER:','NMSDK_DEPLOY_ROOT:','Qt6_DIR:','Qt5_DIR:'))and'='in line}if p.is_file()else{}))
print(json.dumps(rows))
'''
print(json.dumps(remote('M40-Linux-window2-exact-build-scope','17',s))[:2500])
