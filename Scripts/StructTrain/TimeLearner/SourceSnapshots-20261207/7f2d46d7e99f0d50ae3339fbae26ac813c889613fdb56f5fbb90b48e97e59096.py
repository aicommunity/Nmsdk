from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;O=Path(p['base'])/'readbacks'/p['job'];out={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()}
for name in ['report.json','result.json']:
 f=O/name
 if f.is_file():out[name]=json.loads(f.read_bytes())
print(json.dumps(out))
'''
rows=[('17','/media/user/Data/TimeLearnerRefactor','Rs-baseline-short-matched-reset-analysis-m40-20261130','Rs-matched-reset-analysis-current17'),('17','/media/user/Data/TimeLearnerRefactor','M40-retire-verified-Rs-fourth-working-copies-20261130','Rs-old-working-copies-retirement-current17'),('11','/home/user/timelearner-refactor','rs-candidate-short-reset-target-last-elder11-20261130','Rs-matched-reset-candidate-current11')]
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as pool:
 fs={pool.submit(remote,name,ip,s.replace('PAYLOAD',repr(dict(base=b,job=j)))):name for ip,b,j,name in rows}
 for f in concurrent.futures.as_completed(fs):
  try:
   v=f.result();print(fs[f],json.dumps({k:x for k,x in v.items()if k not in ['report.json','result.json']})[:2200])
  except Exception as e:print(fs[f],repr(e))
