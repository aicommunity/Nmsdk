from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,shutil,subprocess
r={'tools':{n:shutil.which(n) for n in ('cmake','ninja','g++','ctest')},'Qt5':Path('/usr/lib/x86_64-linux-gnu/cmake/Qt5/Qt5Config.cmake').is_file(), 'gtest':[],'disk_home':shutil.disk_usage('/home/user').free}
for p in (Path('/usr/src/googletest'),Path('/usr/src/gtest')):
 if (p/'CMakeLists.txt').is_file():r['gtest'].append(str(p))
for root in (Path('/home/user/TimeLearnerSdkBuilds'),Path('/home/user/Nmsdk-builds'),Path('/home/user/timelearner-refactor')):
 if root.is_dir():
  for pattern in ('*/build/_deps/googletest-src','*/_deps/googletest-src','*/build/*/_deps/googletest-src','*/*/_deps/googletest-src'):
   for p in root.glob(pattern):
    if (p/'CMakeLists.txt').is_file():r['gtest'].append(str(p))
print(json.dumps(r))
'''
out={}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 fs={pool.submit(remote,'direct-component-environment-'+ip+'-20261205',ip,s):ip for ip in ('11','12')}
 for f,ip in fs.items():
  try:out[ip]=f.result()
  except Exception as e:out[ip]={'error':repr(e)}
(T/'tl-direct-component-build-hosts-20261205.json').write_text(json.dumps(out,indent=2),'utf8')
print(json.dumps(out))
