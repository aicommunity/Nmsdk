from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
N=Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks/stockgen-ns-classic-m40-20261130/train/native');h=json.loads((N/'train_stopped_summary.json').read_bytes())['historical_summary'];eid=h['recovery_ledger']['deliveries'][0]['event']['group_id'];r=None
for p in(N/'composite-measurements').glob('group-*.json'):
 g=json.loads(p.read_bytes())
 if g['group_id']!=eid:continue
 r=dict(file=str(p),file_bytes=p.stat().st_size,logical_request=g['logical_request'],method=g['method_specification'],selection=g['selection'],native_assignment=g['native_group']['assignment'],native_specification=g['native_group']['specification'],native_policy=g['native_group']['policy'],trace_shape=dict(type=type(g['native_group']['traces']).__name__,first_keys=list(g['native_group']['traces'][0])),raw_trials=g['raw_trials']);p=p.with_suffix('')/'full-before.csv';r['csv_head']=p.read_text().splitlines()[:2];break
print(json.dumps(r))
'''
print(json.dumps(remote('Worker4-first-rejected-wave-schema-r2','4',s))[:6500])
