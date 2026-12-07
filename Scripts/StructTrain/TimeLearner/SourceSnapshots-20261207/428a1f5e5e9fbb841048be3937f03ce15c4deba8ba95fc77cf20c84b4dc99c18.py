from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s12=r'''from pathlib import Path
import json,hashlib
A=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');out={}
for name,sha in [('compressed','4e833b1ac673c30f826851390b40958162e14ec0532e60ffd07567d95db05def'),('binding','d0886996452ee6290f2cde60185d101afa141a8a10f0862124b86a02a09f026c')]:
 p=A/'objects/sha256'/sha[:2]/sha;out[name]=dict(path=str(p),exists=p.is_file(),size=p.stat().st_size if p.is_file()else None)
P=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/Elder-ClassicRs-full299-audit-fr1768')
out['cache_exists']=P.is_dir();out['cache_top']=[p.name for p in P.iterdir()]if P.is_dir()else[]
print(json.dumps(out))
'''
se=r'''from pathlib import Path
import json,hashlib,datetime
P=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-ClassicNs-quarter-geometry8-only-20261202')
out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),top=[p.name for p in P.iterdir()])
files=list(P.glob('*/native/execution.json'))
for p in files:
 if p.stat().st_size>16*1024**2:continue
 q=json.loads(p.read_bytes());out['execution']=dict(path=str(p),size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),value={k:v for k,v in q.items()if k not in ['artifacts','source_closure','configuration','measurement_archive','model']})
 out['package_sizes']={n:(p.parent/n).stat().st_size for n in ['train_stopped_state.json','train_learned_state.json','train_stopped_summary.json','train_learned_summary.json']if(p.parent/n).is_file()}
print(json.dumps(out))
'''
def one(t):
 name,ip,s=t
 try:return dict(name=name,access='ok',observation=remote('memory-inputs-'+name+'-20261202',ip,s,timeout=45))
 except Exception as e:return dict(name=name,access='failed',reason=repr(e))
with ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(one,[('Jump12','12',s12),('Elder','11',se)]))
(T/'tl-memory-inputs-and-geometry-boundary-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:print(json.dumps(r,ensure_ascii=False))
