from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json
arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');B=Path('/mnt/disk4tb/TimeLearnerRefactor');name='M40-ClassicRs-AsymRm-Cpair-stopped-model-recognition-20261201-r2';O=B/'readbacks'/name;C=B/'requests'/name
r=dict(catalogues=[str(p.relative_to(arc))for date in('2026-12-01','2026-12-02','2026-12-03')for p in(arc/'experiments'/date).glob('*ClassicRs*Asym*')],source_top=[p.name for p in O.iterdir()],source_case_files=[str(p.relative_to(O))for p in O.glob('asymrm_c1nf/*')],controls_top=[p.name for p in C.iterdir()]if C.is_dir()else None)
for n in ('failure.json','terminal.json','request.json'):
 for role,D in [('output',O),('controls',C)]:
  p=D/n
  if p.is_file():r[role+'-'+n]=json.loads(p.read_bytes())
print(json.dumps(r))
'''
r=remote('ClassicRs-Asym-recognition-lookup','4',s);(T/'tl-ClassicRs-Asym-recognition-lookup-20261203.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r)[:4200])
