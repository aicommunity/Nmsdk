from tl_data4_ops_20261206 import *
s="""from pathlib import Path
import json,sys
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'maintenance/Data4Consolidation-20261206-a1';r={}
for role in('publish-M40-home-pack-a1','catalogue-host8-closed-result-pack-a1'):
 p=O/role
 r[role]={n:json.loads((p/n).read_bytes())for n in('result.json','failure.json')if(p/n).is_file()}
print(json.dumps(r))
"""
r=remote(17,s);save('tl-data4-home-and-host8-catalogue-progress-20261206.json',r)
for k,v in r.items():print(k,[(n,{x:y for x,y in a.items()if x not in('source_objects','restore_candidates')})for n,a in v.items()])
