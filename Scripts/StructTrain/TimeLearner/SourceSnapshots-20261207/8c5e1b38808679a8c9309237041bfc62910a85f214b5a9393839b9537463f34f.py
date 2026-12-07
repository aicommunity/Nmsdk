from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
s12='''from pathlib import Path
import json
B=Path('/home/user/Nmsdk-experiments');J='Jump12-final-ClassicNs-Fast3-DATA4-audit-and-native-import-20261205-r1';O=B/'readbacks'/J
r={'files':[p.name for p in O.iterdir()]}
for n in ('failure.json','terminal.json','prepared.json'):
 if (O/n).is_file():r[n]=json.loads((O/n).read_bytes())
if (O/'worker.log').is_file():r['tail']=(O/'worker.log').read_text()[-2500:]
print(json.dumps(r))
'''
s11='''from pathlib import Path
import json
roots=[Path('/home/user/timelearner-refactor'),Path('/home/user/Nmsdk/build'),Path('/home/user/Nmsdk-builds'),Path('/home/user/TimeLearnerSdkBuilds')]
r={'roots':{},'gtest_caches':[]}
for root in roots:
 if root.is_dir():
  r['roots'][str(root)]=[p.name for p in root.iterdir() if p.is_dir()][:40]
  for pattern in ('*/CMakeCache.txt','*/*/CMakeCache.txt','*/*/*/CMakeCache.txt'):
   for p in root.glob(pattern):
    lines=[x for x in p.read_text(errors='replace').splitlines() if not x.startswith('//') and any(w in x for w in ('GTEST_SOURCE','GTest_DIR','googletest_SOURCE_DIR','gtest_SOURCE_DIR'))]
    if lines:r['gtest_caches'].append(dict(path=str(p),entries=lines))
print(json.dumps(r))
'''
out={}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 fs={pool.submit(remote,'final-import-cache-'+ip+'-20261205',ip,s,timeout=55):ip for ip,s in [('12',s12),('11',s11)]}
 for f,ip in fs.items():
  try:out[ip]=f.result()
  except Exception as e:out[ip]={'error':repr(e)}
(T/'tl-final-import-and-Elder-cache-20261205.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
for ip,v in out.items():print(ip,json.dumps(v,ensure_ascii=False)[:4500])
