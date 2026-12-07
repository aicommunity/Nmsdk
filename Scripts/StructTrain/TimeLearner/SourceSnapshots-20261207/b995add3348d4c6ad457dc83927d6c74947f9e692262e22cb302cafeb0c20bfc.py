from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json,subprocess
B=Path(BASE);out={}
for name in JOBS:
 O=B/'readbacks'/name;v={}
 for n in ['terminal.json','failure.json','progress.json','result.json']:
  if(O/n).exists():
   q=json.loads((O/n).read_bytes());v[n]=({k:w for k,w in q.items()if k not in('cases','receipt')}if n=='result.json'else q)
 v['json_files']=[p.name for p in O.glob('*.json')][:20];out[name]=v
print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'current-readback-'+ip,ip,s.replace('BASE',repr(b)).replace('JOBS',repr(j)),timeout=55):ip for ip,b,j in [('4','/home/user/Nmsdk-experiments',['Jump12-Train-Test-SDK-independent-replay4-20261130']),('11','/home/user/timelearner-refactor',['Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4'])]}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:6500])
  except BaseException as ex:print(fs[f],str(ex))
