import sys,os,base64,io,tarfile,hashlib,concurrent.futures
sys.path.insert(0,os.environ['TEMP'])
from tl_data4_ops_20261206 import *
def one(h):
 cfg=dict(base=BASE[h],label='source-code-audit-a2'if h in(8,14)else'source-code-audit-a1')
 c='''from pathlib import Path
import json,io,tarfile,base64,hashlib
O=Path(CFG['base'])/'maintenance/PostMigrationClosure-20261207-a1'/CFG['label'];assert(O/'result.json').is_file()and not(O/'failure.json').exists();buf=io.BytesIO()
with tarfile.open(fileobj=buf,mode='w:gz')as t:
 for p in sorted((O/'sources').iterdir()):
  assert p.is_file()and not p.is_symlink();t.add(p,arcname='sources/'+p.name,recursive=False)
 for n in('result.json','script-locations.jsonl.gz'):t.add(O/n,arcname=n,recursive=False)
raw=buf.getvalue();assert len(raw)<32*1024**2;print(json.dumps(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())))
''';x=remote(h,'CFG='+repr(cfg)+'\n'+c,timeout=600);raw=base64.b64decode(x['base64']);assert hashlib.sha256(raw).hexdigest()==x['sha256'];O=T/('tl-postmigration-source-bank-'+str(h));O.mkdir(exist_ok=False)
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz')as t:
  for m in t:
   assert m.isfile()and'..'not in m.name and not m.name.startswith('/');p=O/m.name;p.parent.mkdir(parents=True,exist_ok=True);data=t.extractfile(m).read();p.write_bytes(data)
   if m.name.startswith('sources/'):assert hashlib.sha256(data).hexdigest()==p.name[:64]
 return dict(host=h,files=len(list((O/'sources').iterdir())),wire_bytes=len(raw))
with concurrent.futures.ThreadPoolExecutor(4)as p:
 for x in p.map(one,[11,17,12,4]):print(x,flush=True)
