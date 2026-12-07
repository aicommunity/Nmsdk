from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;O=Path(p['base'])/'readbacks'/p['job'];v={n:json.loads((O/n).read_bytes())for n in ['progress.json','terminal.json','failure.json']if(O/n).is_file()};print(json.dumps(v))
'''
rows=[('17','/media/user/Data/TimeLearnerRefactor','ClassicRs-baseline-fourth-reset-full-primary-20261130'),('4','/home/user/Nmsdk-experiments','Elder-ClassicRs-pair-independent-reader4-20261130-r2'),('11','/home/user/timelearner-refactor','rs-candidate-short-continuous-target-last-elder11-20261130')]
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as pool:
 fs={pool.submit(remote,'new-owned-status-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,job=j)))):ip for ip,b,j in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:6500])
  except Exception as e:print(fs[f],repr(e))
