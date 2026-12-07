from tl_remote_api_20261130 import *
import concurrent.futures
rows=[('4','/home/user/Nmsdk-experiments','Win14-ClassicRs-roundrobin-cold-independent-full-audit4-20261130'),('17','/media/user/Data/TimeLearnerRefactor','ClassicRs-baseline-short-reset-and-stream-full-primary-20261130'),('11','/home/user/timelearner-refactor','rs-candidate-short-continuous-target-first-elder11-20261130')]
s=r'''from pathlib import Path
import json,shutil,datetime
p=PAYLOAD;B=Path(p['base']);O=B/'readbacks'/p['job'];out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),free_gib=round(shutil.disk_usage(B).free/1024**3,3))
for n in ['terminal.json','failure.json','progress.json']:
 f=O/n
 if f.is_file():out[n]=json.loads(f.read_bytes())
print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as pool:
 fs={pool.submit(remote,j+'-bounded-readback',ip,s.replace('PAYLOAD',repr(dict(base=b,job=j)))):j for ip,b,j in rows}
 for f in concurrent.futures.as_completed(fs):
  try: print(fs[f],json.dumps(f.result())[:5200])
  except Exception as e: print(fs[f],repr(e))
