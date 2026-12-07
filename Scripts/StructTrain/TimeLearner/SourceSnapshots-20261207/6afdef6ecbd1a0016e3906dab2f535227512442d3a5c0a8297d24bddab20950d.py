from tl_remote_api_20261130 import *
s="""from pathlib import Path
import json
h=json.loads(Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks/stockgen-ns-branch-m40-20261130/train/native/train_stopped_summary.json').read_bytes())['historical_summary'];r={}
for k in ['rejections','recovery_ledger']:
 v=h[k];r[k]=dict(type=type(v).__name__,size=len(v),example=v[0]if type(v)is list and v else {x:dict(type=type(y).__name__,size=len(y)if hasattr(y,'__len__')else None,example=y[0]if type(y)is list and y else list(y)[:3]if type(y)is dict else y)for x,y in v.items()})
print(json.dumps(r))
"""
r=remote('Worker4-rejections-schema-r4','4',s);print(json.dumps(r)[:4200])
