from tl_publish_closed_batch_20261206 import *
source=BASE[12]+'/maintenance/Data4Consolidation-20261207-a1';roles=['restore-retained-runtime4-a1','restore-Windows14-eight-observations-a1']
c='''from pathlib import Path
import sys,json,hashlib
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/data4-storage-9e89d045c98a-20261206';S=Path(CFG['source']);sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.contained_process import inspect
rows=[];closures={}
for role in CFG['roles']:
 O=S/role;closures[role]=inspect(O/'contained');assert closures[role]['all_processes_closed']and(O/'result.json').is_file()and not(O/'failure.json').exists()
 for p in sorted(O.rglob('*')):
  if not p.is_file():continue
  rel=p.relative_to(O)
  if len(rel.parts)==1 or rel.parts[0]=='contained'or p.name=='restoration.json':
   assert not p.is_symlink();rows.append(dict(relative_path=p.relative_to(S).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size))
print(json.dumps(dict(items=rows,closures=closures)))
''';config=dict(source=source,roles=roles);x=remote(12,'CFG='+repr(config)+'\n'+c);save('tl-data4-extra-real-restoration-evidence-source-20261207.json',x);assert sum(r['bytes']for r in x['items'])<32*1024**2
x=run(12,source,x['items']);save('tl-data4-extra-real-restoration-evidence-publication-20261207.json',x);print(json.dumps(dict(completed=True,catalogue=x['catalogue'])))
