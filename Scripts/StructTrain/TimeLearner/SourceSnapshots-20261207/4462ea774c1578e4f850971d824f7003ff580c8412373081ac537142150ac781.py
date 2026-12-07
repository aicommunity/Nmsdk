from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,shutil,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for j in ['rs-baseline-short-continuous-rotation2-m40-20261130','M40-published-temporal-report-cache-20261130-r2']:
 O=B/'readbacks'/j;v={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','progress.json']if(O/n).is_file()}
 if(O/'result.json').is_file():
  r=json.loads((O/'result.json').read_bytes());v['science']=dict(counts=r['metrics']['pooled_counts'],target=next(x for x in r['actual_timing_and_events']if x['sample_id']=='phasea-row-0'))
 out[j]=v
print(json.dumps(out))
'''
print(json.dumps(remote('M40-Rs-rotation2-and-shared-cache-latest','17',s))[:6500])
