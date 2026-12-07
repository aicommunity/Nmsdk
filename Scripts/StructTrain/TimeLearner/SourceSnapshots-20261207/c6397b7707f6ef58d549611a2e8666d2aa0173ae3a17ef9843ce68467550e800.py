from tl_publish_closed_batch_20261206 import *
source=BASE[12]+'/maintenance/Data4Consolidation-20261206-a1'
c="""from pathlib import Path
import sys,json,hashlib
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/data4-storage-9e89d045c98a-20261206';S=Path(SOURCE);sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.contained_process import inspect
roles=['catalogue-and-known-links-acceptance-a1','restore-host8-and-M40-catalogues-a1','restore-local-metrics-report-cache-a1','restore-all-working-documents-a1'];rows=[];closures={}
for role in roles:
 O=S/role;closures[role]=inspect(O/'contained');assert closures[role]['all_processes_closed']
 candidates=[p for p in O.iterdir()if p.is_file()and p.suffix in('.json','.txt','.py')]
 candidates.extend(p for p in(O/'contained').rglob('*')if p.is_file()and p.suffix in('.json','.log'))
 for p in sorted(candidates):
  assert not p.is_symlink();raw=p.read_bytes();rows.append(dict(relative_path=p.relative_to(S).as_posix(),sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw)))
assert rows and len(rows)<250 and sum(r['bytes']for r in rows)<32*1024**2
print(json.dumps(dict(source_root=str(S),items=rows,closures=closures)))
""".replace('SOURCE',repr(source))
x=remote(12,c);save('tl-data4-restoration-receipts-source-manifest-20261206.json',x);z=run(12,source,x['items']);save('tl-data4-restoration-receipts-published-20261206.json',dict(source_manifest=x,publication=z,all_closures_verified=True));print(json.dumps(dict(completed=True,files=len(x['items']),catalogue=z['catalogue'])),flush=True)
