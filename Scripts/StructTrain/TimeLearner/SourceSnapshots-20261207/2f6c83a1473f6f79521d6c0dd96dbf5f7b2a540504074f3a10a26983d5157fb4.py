from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;O=Path(p['base'])/'readbacks'/p['job'];v={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()}
f=O/'result.json'
if f.is_file():
 r=json.loads(f.read_bytes());v['science']={k:r[k]for k in ['metrics','actual_timing_and_events','quiet_tail_seconds','matched_reset_control_pending']}
print(json.dumps(v))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
 fs={pool.submit(remote,'Rs-short-stream-current-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,job=j)))):ip for ip,b,j in [('11','/home/user/timelearner-refactor','rs-candidate-short-continuous-target-last-elder11-20261130'),('17','/media/user/Data/TimeLearnerRefactor','rs-baseline-short-continuous-target-last-m40-20261130')]}
 for f in concurrent.futures.as_completed(fs):
  try:
   v=f.result();summary={k:x for k,x in v.items()if k!='science'}
   if 'science'in v:summary['counts']=v['science']['metrics']['pooled_counts'];summary['timing']=v['science']['actual_timing_and_events']
   print(fs[f],json.dumps(summary)[:5000])
  except Exception as e:print(fs[f],repr(e))
