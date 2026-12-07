from tl_remote_api_20261130 import *
s="""from pathlib import Path
import json
p=Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks/stockgen-ns-branch-m40-20261130/train/native/train_stopped_summary.json');s=json.loads(p.read_bytes());h=s['historical_summary'];print(json.dumps(dict(keys=list(h),values={k:dict(type=type(v).__name__,size=len(v)if hasattr(v,'__len__')else None,first=(next(iter(v.items()))if type(v)is dict and v else v[:1]if type(v)is list else v))for k,v in h.items()if 'reject'in k or 'recover'in k},summary_keys=list(s))))
"""
print(json.dumps(remote('Worker4-rejections-schema-r2','4',s))[:11000])
