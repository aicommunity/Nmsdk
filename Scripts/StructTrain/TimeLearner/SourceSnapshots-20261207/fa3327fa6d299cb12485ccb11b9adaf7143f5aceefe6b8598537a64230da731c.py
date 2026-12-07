from tl_publish_closed_batch_20261206 import *
source=BASE[12]+'/maintenance/Data4Consolidation-20261207-a1/final-host-and-support-restoration-a3'
c='''from pathlib import Path
import sys,json,hashlib
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG);sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.contained_process import inspect
assert inspect(O/'contained')['all_processes_closed']and(O/'result.json').is_file()and not(O/'failure.json').exists();rows=[]
for p in sorted(O.rglob('*')):
 if not p.is_file():continue
 rel=p.relative_to(O)
 if len(rel.parts)==1 or rel.parts[0]=='contained'or p.name=='restoration.json':
  assert not p.is_symlink();rows.append(dict(relative_path=rel.as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size))
print(json.dumps(rows))
'''.replace('CFG',repr(source));items=remote(12,c);assert sum(r['bytes']for r in items)<32*1024**2
x=run(12,source,items);save('tl-data4-final-support-restoration-evidence-publication-20261207.json',x);print(json.dumps(dict(completed=True,files=len(items),catalogue=x['catalogue'])))
