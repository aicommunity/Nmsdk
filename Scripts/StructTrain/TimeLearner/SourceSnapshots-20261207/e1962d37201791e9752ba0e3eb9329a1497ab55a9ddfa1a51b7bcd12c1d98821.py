from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json
B=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/Worker4-BranchNs-Cpair-independent48-gallery96-20261203-r1');r={}
for role in ('soma','lt_potential'):
 D=B/role;r[role]=dict(files=[p.name for p in D.glob('*.json')][:12])
 for n in ('manifest.json','gallery-manifest.json','report.json'):
  p=D/n
  if p.exists():r[role][n]=json.loads(p.read_bytes())
print(json.dumps(r))
'''
r=remote('BranchNs-gallery-manifest','4',s);(T/'tl-BranchNs-gallery-manifest-20261203.json').write_text(json.dumps(r,indent=2),'utf8')
for k,v in r.items():
 print(k,list(v));print(json.dumps(v,ensure_ascii=False)[:2000])
