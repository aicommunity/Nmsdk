from tl_remote_api_20261130 import *
import zlib
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');head='466cd421783e11753b544e2fd92c1b24d5e7fc86'
def git(*a,**kw):return subprocess.check_output(['git','-C',str(R),*a],**kw)
tree=git('rev-parse',head+'^{tree}').decode().strip();ids={head,tree}
for line in git('ls-tree','-r','-t',head).decode().splitlines():
 meta,path=line.split('\t');mode,kind,oid=meta.split()
 if kind=='tree'or(kind=='blob'and('/'not in path or path.startswith('Scripts/'))):ids.add(oid)
raw=git('pack-objects','--stdout','--no-reuse-delta','--window=0',input=('\n'.join(sorted(ids))+'\n').encode());(T/'tl-466-Python-scope.pack').write_bytes(raw);print('objects',len(ids),'pack',len(raw));q=dict(commit=head,tree=tree,pack_sha256=hashlib.sha256(raw).hexdigest(),pack=base64.b64encode(raw).decode())
s=r'''from pathlib import Path
import base64,hashlib,json,subprocess,shutil,sys
p=PAYLOAD;B=Path('/home/user/Nmsdk-experiments');B.mkdir(exist_ok=True)
assert B.resolve(strict=True)==B and shutil.disk_usage(B).free>36*1024**3
A=B/'operators/fleet-workspace-466-20261130';A.parent.mkdir(exist_ok=True);assert not A.exists();A.mkdir()
raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256'];subprocess.run(['git','init','-q',str(A)],check=True,capture_output=True);subprocess.run(['git','-C',str(A),'config','core.autocrlf','false'],check=True);subprocess.run(['git','-C',str(A),'index-pack','--stdin'],input=raw,check=True,capture_output=True);(A/'.git/shallow').write_text(p['commit']+'\n','ascii');assert subprocess.check_output(['git','-C',str(A),'rev-parse',p['commit']+'^{tree}'],text=True).strip()==p['tree'];subprocess.run(['git','-C',str(A),'sparse-checkout','init','--cone'],check=True,capture_output=True);subprocess.run(['git','-C',str(A),'sparse-checkout','set','Scripts'],check=True,capture_output=True);subprocess.run(['git','-C',str(A),'checkout','-qb','codex/fleet-workspace',p['commit']],check=True,capture_output=True);assert not subprocess.check_output(['git','-C',str(A),'status','--porcelain','--ignore-submodules=all','--untracked-files=all'])
sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
_source_snapshot(A,p['commit']);[ (B/n).mkdir(exist_ok=True)for n in ['requests','readbacks']]
registry=B/'resource-reservations.sqlite3';created=not registry.exists()
if created:pool=Reservations(registry,capacity=dict(slots=1,memory_bytes=16*1024**3,disk_bytes=16*1024**3))
else:pool=Reservations.open_existing(registry)
print(json.dumps(dict(actor=str(A),commit=p['commit'],source_clean=True,new_registry=created,reservations=pool.inspect(),SDK_changed=False)))
'''.replace('PAYLOAD',repr(q))
r=remote('jump12-new-actor','12',s,timeout=55);print(json.dumps(r)[:2500])
