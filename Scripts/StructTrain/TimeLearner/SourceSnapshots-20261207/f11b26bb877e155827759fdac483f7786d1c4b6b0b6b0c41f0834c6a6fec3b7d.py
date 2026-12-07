from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import os,json,hashlib,datetime
root=Path('/home/user/timelearner-refactor/framework-initial-threshold-normal-a4');files={}
for base,dirs,names in os.walk(root):
 dirs[:]=[d for d in dirs if d!='.git']
 for name in names:
  p=Path(base)/name
  if p.is_symlink():raise RuntimeError('dependency_source_symlink:'+str(p))
  raw=p.read_bytes();files[p.relative_to(root).as_posix()]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
raw=json.dumps(files,sort_keys=True,separators=(',',':')).encode()
print(json.dumps(dict(kind='read_only_physical_dependency_source',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),root=str(root),files=files,file_count=len(files),source_bytes=sum(v['bytes'] for v in files.values()),namespace_sha256=hashlib.sha256(raw).hexdigest(),exclusions=['.git'],Git_integrity_attested=False,limitation='Existing dependency checkout has a missing alternates object store; no repair or commit provenance claim. This exact physical source is independently hashed for the component-only build and must be retained in the external primary archive.')))
'''
r=remote('final-component-Elder-GTest-physical-namespace-20261205','11',s,timeout=55)
(T/'tl-final-component-Elder-GTest-physical-namespace-20261205.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
print(r['file_count'],r['source_bytes'],r['namespace_sha256'])
