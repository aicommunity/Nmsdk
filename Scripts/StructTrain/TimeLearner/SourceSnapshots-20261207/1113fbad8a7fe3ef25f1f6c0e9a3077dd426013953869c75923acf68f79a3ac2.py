from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;O=Path(p['base'])/'readbacks'/p['job'];out={n:json.loads((O/n).read_bytes())for n in ['progress.json','terminal.json','failure.json']if(O/n).is_file()};f=O/'result.json'
if f.is_file():
 r=json.loads(f.read_bytes());out['science']=dict(counts=r['metrics']['pooled_counts'],timing=r['actual_timing_and_events'])
print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
 fs={pool.submit(remote,'Rs-short-reset-current-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,job=j)))):ip for ip,b,j in [('11','/home/user/timelearner-refactor','rs-candidate-short-reset-target-last-elder11-20261130'),('17','/media/user/Data/TimeLearnerRefactor','rs-baseline-short-reset-target-last-m40-20261130')]}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:3400])
  except Exception as e:print(fs[f],repr(e))
