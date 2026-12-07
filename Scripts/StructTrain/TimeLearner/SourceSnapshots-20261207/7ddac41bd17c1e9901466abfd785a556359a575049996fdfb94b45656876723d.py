from tl_data4_ops_20261206 import *
import concurrent.futures

def one(h):
 c="""from pathlib import Path
import json
B=Path(BASE);O=B/'maintenance/Data4Consolidation-20261206-a1';r={}
for role in ('elder-result-pack-a1','elder-result-pack-a2','M40-home-result-pack-a1','linux-result-pack-a1','windows-result-pack-a1','windows-extra-results-a1'):
 p=O/role
 if not p.is_dir():continue
 if(p/'result.json').is_file():x=json.loads((p/'result.json').read_bytes());d=x.get('deferred',[])
 else:d=[json.loads(f.read_bytes())for f in p.glob('case-*/deferred.json')]
 r[role]={'deferred':d}
print(json.dumps(r))
""".replace('BASE',repr(BASE[h]))
 try:r=remote(h,c);save('tl-data4-deferred-review-'+str(h)+'-20261206.json',r);return[h,r]
 except Exception as e:return[h,{'error':str(e)[-800:]}]
with concurrent.futures.ThreadPoolExecutor(6)as p:r=list(p.map(one,[11,17,12,4,8,14]))
for h,z in r:print(h,json.dumps(z)[-6500:])
