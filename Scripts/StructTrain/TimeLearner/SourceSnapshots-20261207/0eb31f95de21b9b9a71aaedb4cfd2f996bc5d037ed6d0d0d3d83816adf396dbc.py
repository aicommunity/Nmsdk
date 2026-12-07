from tl_publish_closed_batch_20261206 import *
import argparse
p=argparse.ArgumentParser();p.add_argument('host',type=int);p.add_argument('--source');p.add_argument('--label',default='');a=p.parse_args();h=a.host
source=a.source or BASE[h]+'/maintenance/Data4Consolidation-20261206-a1/linux-result-pack-a1'
receipt_prefix='tl-data4-completed-host-'+str(h)+('-'+a.label if a.label else'')
code='''from pathlib import Path
import json,sys,hashlib
B=Path(BASE);A=B/'operators/data4-storage-c87b40a877f0-20261206';O=Path(SOURCE);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.contained_process import inspect
closure=inspect(O/'contained');assert closure['all_processes_closed']
assert(O/'result.json').is_file() and not(O/'failure.json').exists()
rows=[]
for p in sorted(O.rglob('*')):
 if p.is_file():
  assert not p.is_symlink()and p.resolve()==p
  before=p.stat();d=hashlib.sha256()
  with p.open('rb')as f:
   for b in iter(lambda:f.read(1024**2),b''):d.update(b)
  after=p.stat();assert(before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns)
  rows.append(dict(relative_path=p.relative_to(O).as_posix(),sha256=d.hexdigest(),bytes=after.st_size))
print(json.dumps(dict(source_root=str(O),items=rows,closure=closure)))
'''
for k,v in [('BASE',BASE[h]),('SOURCE',source)]:code=code.replace(k,repr(v))
x=remote(h,code,timeout=600);save(receipt_prefix+'-source-manifest-20261206.json',x)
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
 print(json.dumps(dict(host=h,batch=i+1,total_batches=len(batches),bytes=sum(r['bytes']for r in items))),flush=True)
 if sum(row['bytes']for row in items)>2*1024**3:
  from tl_publish_large_closed_batch_20261206 import run as publish_large
  z=publish_large(h,x['source_root'],items)
 else:z=run(h,x['source_root'],items)
 results.append(z)
 save(receipt_prefix+'-published-batches-20261206.json',dict(host=h,source_root=x['source_root'],source_manifest=x,batches=results,complete=len(results)==len(batches)))
print(json.dumps(dict(host=h,complete=True,batches=len(results),files=len(x['items']))),flush=True)
