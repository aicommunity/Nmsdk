from tl_remote_api_20261130 import *
s="""from pathlib import Path
import json
s=json.loads(Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks/stockgen-ns-branch-m40-20261130/train/native/train_stopped_summary.json').read_bytes());h=s['historical_summary'];r={}
for k in ['rejections','recovery_ledger']:
 r[k]={x:dict(type=type(v).__name__,size=len(v)if hasattr(v,'__len__')else None,example=(v[0]if type(v)is list and v else list(v)[:3]if type(v)is dict else v))for x,v in h[k].items()};
print(json.dumps(r))
"""
r=remote('Worker4-rejections-schema-r3','4',s);print(json.dumps(r)[:6000])
