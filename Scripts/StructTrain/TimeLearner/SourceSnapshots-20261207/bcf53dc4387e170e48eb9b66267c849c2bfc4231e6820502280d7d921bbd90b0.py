from tl_data4_ops_20261206 import *
import concurrent.futures

def one(h):
 c="""from pathlib import Path
import json,sys
B=Path(BASE);r={}
for role in('current-legacy-space-a1','catalogue-host17-closed-result-pack-a1','restore-host8-and-M40-catalogues-a1'):
 O=B/'maintenance/Data4Consolidation-20261206-a1'/role
 r[role]={n:json.loads((O/n).read_bytes())for n in('result.json','failure.json')if(O/n).is_file()}
r['runtime_directories']=[str(p)for p in B.iterdir()if p.is_dir()and not p.is_symlink()and p.name.startswith(('runtime','pkg-'))and not any(x in p.name.lower()for x in('axone','arbor'))]
print(json.dumps(r))
""".replace('BASE',repr(BASE[h]))
 try:r=remote(h,c);save('tl-data4-restoration-and-runtime-overview-'+str(h)+'-20261206.json',r);return[h,r]
 except Exception as e:return[h,dict(error=str(e)[-800:])]
with concurrent.futures.ThreadPoolExecutor(4)as p:r=list(p.map(one,[11,17,12,4]))
for h,z in r:
 print(h,'runtime_dirs',len(z.get('runtime_directories',[])))
 for k,v in z.items():
  if k!='runtime_directories':print(k,str(v)[-1400:])
