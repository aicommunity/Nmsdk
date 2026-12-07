import os,sys,json,concurrent.futures
from pathlib import Path
sys.path.insert(0,os.environ['TEMP']);from tl_data4_ops_20261206 import *
src=(T/'tl_postmigration_git_census_worker_20261207.py').read_text(encoding='utf-8')
def one(h):
 roots={}
 for n in(f'tl-consolidation-Git-{h}-20261206.json',f'tl-consolidation-extra-Git-{h}-20261206.json'):
  p=T/n
  if not p.exists():continue
  x=json.loads(p.read_bytes());x=json.loads(x['stdout'])if'stdout'in x else x
  for r in x.get('repositories',[]):roots[r['repository']]=r
 paths=set(roots)
 for r in roots.values():paths.update(p for p in r.get('worktree_paths',[])if not p.endswith('/.git'))
 x=remote(h,'HOST='+repr(str(h))+'\nPATHS='+repr(sorted(paths))+'\n'+src,timeout=2400);save(f'tl-postmigration-Git-{h}-20261207.json',x)
 rs=x.get('repositories',[]);return dict(host=h,repositories=len(rs),modified=sum(bool(r.get('modified'))for r in rs),untracked=sum(bool(r.get('untracked'))for r in rs),errors=sum(bool(r.get('error'))for r in rs))
with concurrent.futures.ThreadPoolExecutor(6)as p:
 for x in p.map(one,[11,17,12,4,8,14]):print(json.dumps(x),flush=True)
