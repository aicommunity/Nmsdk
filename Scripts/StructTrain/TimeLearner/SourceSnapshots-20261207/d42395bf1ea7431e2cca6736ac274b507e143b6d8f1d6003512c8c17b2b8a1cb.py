from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;O=Path('/home/user/Nmsdk-experiments/readbacks')/p;out={n:json.loads((O/n).read_bytes())for n in ['progress.json','terminal.json','failure.json','capacitance-declaration-tests.json']if(O/n).is_file()}
for value in out.values():
 if type(value)is dict:value.pop('log',None)
f=O/'C-On/cold-start-accepted.json'
if f.is_file():out['cold_start']=json.loads(f.read_bytes())
print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
 fs={pool.submit(remote,name,ip,s.replace('PAYLOAD',repr(j))):ip for ip,j,name in [('12','branch-rs-capacitance-matched-cold-pair-jump12-20261130','Branch-Rs-COn-initial-current12'),('4','ClassicRs-candidate-fourth-reset-independent-reader4-20261130','candidate-causal-reader-current4')]}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:2700])
  except Exception as e:print(fs[f],repr(e))
