from tl_data4_ops_20261206 import *
def one(h):
 c='''from pathlib import Path
import json,os,shutil
B=Path(CFG);r=[]
for p in sorted(B.iterdir()):
 if p.is_dir()and not p.is_symlink()and p.name.startswith(('runtime','pkg-'))and not any(x in p.name.lower()for x in('axone','arbor')):
  links=[]
  for q in p.iterdir():
   if q.is_symlink():links.append(dict(path=str(q),target=os.readlink(q),resolved=str(q.resolve()),isdir=q.is_dir()))
  r.append(dict(path=str(p),links=links))
print(json.dumps(dict(dirs=len(r),free_bytes=shutil.disk_usage(B).free,with_links=[x for x in r if x['links']][:12],all=r)))
'''.replace('CFG',repr(BASE[h]))
 x=remote(h,c,timeout=60);save('tl-data4-runtime-links-'+str(h)+'-20261207.json',x);return h,{k:v for k,v in x.items()if k!='all'}
with concurrent.futures.ThreadPoolExecutor(3)as p:
 for h,x in p.map(one,[11,12,4]):print(h,json.dumps(x,ensure_ascii=False))
