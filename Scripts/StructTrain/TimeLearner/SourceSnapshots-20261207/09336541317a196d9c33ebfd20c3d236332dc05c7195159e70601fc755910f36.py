from tl_data4_ops_20261206 import *
def one(h):
 c='''from pathlib import Path
import json,shutil
B=Path(CFG);r={}
for role in['retained-runtime-capsule-a1','final-host-and-support-restoration-a1','final-global-physical-footprint-a1']:
 O=B/'maintenance/Data4Consolidation-20261207-a1'/role
 if O.is_dir():r[role]={n:json.loads((O/n).read_bytes())for n in('result.json','failure.json','progress.json')if(O/n).is_file()}
print(json.dumps(r))
'''.replace('CFG',repr(BASE[h]));x=remote(h,c);save('tl-data4-final-jobs-'+str(h)+'-20261207.json',x);return h,x
with concurrent.futures.ThreadPoolExecutor(3)as p:
 for h,x in p.map(one,[4,12,17]):print(h,json.dumps(x,ensure_ascii=False)[:5000])
