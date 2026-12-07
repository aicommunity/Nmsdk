from tl_publish_windows_Data4_batch_20261206 import *
import time
h=8
while True:
 s="from pathlib import Path;import json;O=Path('/media/user/Data/TimeLearnerRefactor/maintenance/Data4Consolidation-20261206-a1/M40-home-result-pack-a1');print(json.dumps(dict(complete=(O/'result.json').is_file(),failed=(O/'failure.json').is_file())))"
 a=remote(17,s)
 s="""from pathlib import Path
import json,sys
B=Path('D:/Projects/TimeLearnerWorker');A=B/'operators/data4-storage-c87b40a877f0-20261206';O=B/'maintenance/Data4Consolidation-20261206-a1';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import task
r={}
for role,name in [('main','TimeLearner-Data4ClosedResultsPack-8-20261206-a1'),('extra','TimeLearner-Data4ClosedExtrasPack-8-20261206-a1')]:
 p=O/('windows-result-pack-a1'if role=='main'else'windows-extra-results-a1');r[role]=dict(task=task(name),complete=(p/'result.json').is_file(),failure=(p/'failure.json').read_text()if(p/'failure.json').exists()else None)
print(json.dumps(r))
"""
 b=remote(8,s)
 for v in b.values():assert not v['failure'],v
 if (a['complete']or a['failed'])and all(v['complete']and v['task']['state']==3 and v['task']['instances']==0 and v['task']['last_result']==0 for v in b.values()):break
 print(json.dumps(dict(waiting_for_home_and_closed_windows_source=True,home=a,Windows=b)),flush=True);time.sleep(30)

s="""from pathlib import Path
import hashlib,json
p=Path('D:/Projects/TimeLearnerWorker/maintenance/Data4Consolidation-20261206-a1/smb-publication-preflight-a1/result.json');raw=p.read_bytes();print(json.dumps(dict(source_root=str(p.parent),items=[dict(relative_path=p.name,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))])))
"""
z=remote(8,s);smoke=run_windows(8,z['source_root'],z['items']);save('tl-data4-Windows8-production-SMB-smoke-20261206.json',smoke)
for label,role in [('main','windows-result-pack-a1'),('extra','windows-extra-results-a1')]:
 source=BASE[h]+'/maintenance/Data4Consolidation-20261206-a1/'+role
 s='''from pathlib import Path
import hashlib,json
root=Path(SOURCE).absolute();assert(root/'result.json').is_file()and not(root/'failure.json').exists();rows=[]
for p in sorted(root.rglob('*')):
 if p.is_file():
  assert not p.is_symlink()and p.resolve()==p
  before=p.stat();d=hashlib.sha256()
  with p.open('rb')as f:
   for b in iter(lambda:f.read(1024**2),b''):d.update(b)
  after=p.stat();assert(before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns)
  rows.append(dict(relative_path=p.relative_to(root).as_posix(),sha256=d.hexdigest(),bytes=after.st_size))
print(json.dumps(dict(source_root=str(root),items=rows)))
'''.replace('SOURCE',repr(source))
 x=remote(8,s,timeout=600);save('tl-data4-Windows8-'+label+'-source-manifest-20261206.json',x)
 batches=[];current=[];size=0
 for row in x['items']:
  assert row['bytes']<=8*1024**3,row
  if row['bytes']>2*1024**3:
   if current:batches.append(current);current=[];size=0
   batches.append([row]);continue
  if current and(size+row['bytes']>2*1024**3 or len(current)>=9500):batches.append(current);current=[];size=0
  current.append(row);size+=row['bytes']
 if current:batches.append(current)
 results=[]
 for i,items in enumerate(batches):
  print(json.dumps(dict(host=8,scope=label,batch=i+1,total_batches=len(batches))),flush=True)
  if sum(row['bytes']for row in items)>2*1024**3:
   from tl_publish_large_windows_Data4_batch_20261206 import run_windows as publish_large_windows
   results.append(publish_large_windows(h,x['source_root'],items))
  else:results.append(run_windows(h,x['source_root'],items))
  save('tl-data4-Windows8-'+label+'-published-batches-20261206.json',dict(host=8,source_manifest=x,batches=results,complete=len(results)==len(batches)))
print('ALL_WINDOWS8_PACKAGES_PUBLISHED',flush=True)
