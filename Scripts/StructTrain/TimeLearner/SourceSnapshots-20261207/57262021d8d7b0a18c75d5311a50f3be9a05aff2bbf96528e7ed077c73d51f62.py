from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
N=Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks/stockgen-ns-classic-m40-20261130/train/native');e=json.loads((N/'execution.json').read_bytes());r=dict(archive=e.get('measurement_archive'),last_artifacts=[v['path']for v in e['artifacts']][-15:]);p=N/'composite-measurements/group-000024.json';v=json.loads(p.read_bytes());r['group_shape']={k:dict(type=type(x).__name__,size=len(x)if hasattr(x,'__len__')else None,keys=list(x)if type(x)is dict else None)for k,x in v.items()};r['group_scalars']={k:x for k,x in v.items()if type(x)not in(list,dict)};p=N/'composite-measurements/group-000024/full-before.csv';f=p.open();r['csv_first_lines']=[next(f)for i in range(2)];print(json.dumps(r))
'''
print(json.dumps(remote('Worker4-rejected-group-schema','4',s))[:4500])
