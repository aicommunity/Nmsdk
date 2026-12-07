from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/ClassicRs-short-matched-reset-pairs-Soma-LT-report4-20261130');meta=json.loads((O/'LT-baseline-continuous.json').read_bytes());row=next(r for r in meta['trials']if r['sample_id']=='phasea-row-0');out=dict(views=row['views'],figure_metadata_files=[str(p.relative_to(O))for p in(O/'figures').glob('*.json')]);
for p in(O/'figures').glob('*.json'):
 v=json.loads(p.read_bytes());out['manifest_keys']=list(v)if isinstance(v,dict)else None;out['first_metadata_record']={k:x for k,x in v.items()if k in ['figures']and isinstance(x,list)}
 if'first_metadata_record'in out:
  for k in out['first_metadata_record']:out['first_metadata_record'][k]=out['first_metadata_record'][k][:1]
print(json.dumps(out))
'''
print(json.dumps(remote('Rs-short-pair-Soma-LT-figure-index4','4',s))[:6500])
