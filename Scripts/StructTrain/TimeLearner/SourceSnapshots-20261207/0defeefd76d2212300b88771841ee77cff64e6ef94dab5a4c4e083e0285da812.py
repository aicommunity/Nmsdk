from pathlib import Path
import json, os, sys
T = Path(os.environ['TEMP'])
sys.path.insert(0, str(T))
from tl_remote_api_20261130 import remote
script = '''from pathlib import Path
import hashlib,json
A=Path('/media/user/Data/Nmsdk-StructTrainExpArchive')
names=['COn-Train-actual-Test-complete-primary-12-20261130-r2.json','COn-Train-actual-Test-complete-primary-17-20261130-r2.json','COn-closed-figure-publication-12-20261130.json','COn-closed-figure-publication-17-20261130.json']
out=[]
for n in names:
 p=A/'experiments/2026-11-30'/n
 b=p.read_bytes();out.append(dict(path=str(p),size=len(b),sha256=hashlib.sha256(b).hexdigest(),value=json.loads(b)))
related=[]
for d in sorted((A/'experiments').iterdir()):
 if d.name < '2026-11-30': continue
 for p in d.iterdir():
  if p.is_file() and ('COn' in p.name or 'C-On' in p.name) and not 'Rs' in p.name:
   related.append(str(p.relative_to(A)))
print(json.dumps(dict(catalogues=out,related_named_catalogues=related)))
'''
q = remote('CNs-archive-catalogues-20261205','17',script,timeout=55)
(T/'tl-CNs-archive-catalogues-20261205.json').write_text(json.dumps(q,ensure_ascii=False,indent=2),'utf8')
for r in q['catalogues']:
 print(r['path'], r['size'], r['sha256'])
 print(json.dumps(r['value'],ensure_ascii=False)[:8000])
print('RELATED',json.dumps(q['related_named_catalogues']))
