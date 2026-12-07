from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import os,json,hashlib
R=Path('/media/user/Data/Nmsdk-StructTrainExpArchive/cache/timelearner');out=[]
for D in R.iterdir():
 if not D.is_dir()or D.is_symlink():continue
 files=[p for p in D.rglob('*')if p.is_file()];out.append(dict(path=str(D),files=len(files),bytes=sum(p.stat().st_size for p in files),latest_mtime=max((p.stat().st_mtime for p in files),default=None)))
a=R/'Classic-cap24-overviews-qa-fr1487';b=R/'Classic-cap24-overviews-qa-fr1488';checks=[];unmatched=[]
for p in a.rglob('*'):
 if not p.is_file():continue
 q=b/p.relative_to(a)
 if not q.is_file()or p.stat().st_size!=q.stat().st_size:unmatched.append(p.relative_to(a).as_posix());continue
 x=p.read_bytes();y=q.read_bytes()
 if x!=y:unmatched.append(p.relative_to(a).as_posix());continue
 checks.append(dict(relative=p.relative_to(a).as_posix(),size=len(x),sha256=hashlib.sha256(x).hexdigest()))
print(json.dumps(dict(caches=out,duplicate_pair=dict(source=str(a),counterpart=str(b),matched_count=len(checks),matched_bytes=sum(v['size']for v in checks),unmatched=unmatched))))
'''
r=remote('M40-cache-sizes-and-duplicate-pair','17',s)
(T/'tl-M40-cache-size-and-duplicate-pair-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
