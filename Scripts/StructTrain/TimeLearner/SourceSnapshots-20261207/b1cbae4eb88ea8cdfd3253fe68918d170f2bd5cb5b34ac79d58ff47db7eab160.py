from tl_remote_api_20261130 import *
import concurrent.futures
jobs={
 'worker4-audit11-state':('4',r'''from pathlib import Path
import json,sys
B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks/M40-ClassicNs-PSI10-closed-audit4-20261130';r={n:json.loads((O/n).read_bytes())for n in ['owner.json','terminal.json','failure.json','progress.json']if(O/n).is_file()};print(json.dumps(r))
'''),
 'elder-duplicate-candidates':('11',r'''from pathlib import Path
import os,json,subprocess,shutil
B=Path('/home/user/timelearner-refactor');rows=[]
for w,ds,fs in os.walk(B):
 ds[:]=[x for x in ds if x not in('.git','node_modules','.venv')]
 for n in fs:
  if not n.endswith(('.tar.xz','.tar.gz','.tgz','.zip')):continue
  p=Path(w)/n
  if p.is_file()and not p.is_symlink()and p.stat().st_size>=32*1024**2:rows.append(dict(path=str(p),size=p.stat().st_size))
print(json.dumps(dict(archives=sorted(rows,key=lambda r:r['size'],reverse=True),free_bytes=shutil.disk_usage(B).free)))
'''),
 'jump12-first-preflight':('12',r'''from pathlib import Path
import json
B=Path('/home/user/Nmsdk-experiments');j='stockgen-ns-classic-geometry2-jump12-20261130';O=B/'readbacks'/j;C=B/'readbacks'/(j+'-controller');r={}
for root,label in [(O,'native'),(C,'controller')]:
 for n in ['owner.json','terminal.json','failure.json','progress.json','preflight-accepted.json']:
  p=root/n
  if p.is_file():r[label+'/'+n]=json.loads(p.read_bytes())
print(json.dumps(r))
''')}
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as ex:
 futures={ex.submit(remote,k,*v,timeout=55):k for k,v in jobs.items()}
 for f in concurrent.futures.as_completed(futures):
  try:r=f.result();print(futures[f],json.dumps(r)[:3500])
  except Exception as e:print(str(e))
