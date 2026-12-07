from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');caches=[]
for d in B.iterdir():
 if d.is_dir()and any(w in d.name.lower()for w in ['build','window2']):
  for p in [d/'CMakeCache.txt',d/'build/CMakeCache.txt']:
   if p.is_file():
    fields={line.split('=',1)[0]:line.split('=',1)[1]for line in p.read_text(errors='replace').splitlines()if line.startswith(('CMAKE_HOME_DIRECTORY:','CMAKE_COMMAND:','CMAKE_CXX_COMPILER:','NMSDK_DEPLOY_ROOT:','Qt6_DIR:','Qt5_DIR:'))and'='in line};caches.append(dict(path=str(p),fields=fields))
print(json.dumps(caches[-8:]))
'''
print(json.dumps(remote('M40-current-native-build-artifact-scope','17',s))[:3500])
