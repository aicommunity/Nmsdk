from tl_remote_api_20261130 import *
import concurrent.futures
rows=[('11','/home/user/timelearner-refactor','Elder-retire-verified-Rs-short-pair-working-copies-20261130-r2'),('11','/home/user/timelearner-refactor','rs-candidate-short-continuous-rotation2-elder11-20261130-r2')]
s=r'''from pathlib import Path
import json,shutil,datetime
p=PAYLOAD;B=Path(p['base']);O=B/'readbacks'/p['job'];C=B/'requests'/p['job'];out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),free_gib=round(shutil.disk_usage(B).free/1024**3,3))
for base,role in [(O,'output'),(C,'control')]:
 for n in ['terminal.json','failure.json','progress.json']:
  f=base/n
  if f.is_file():out[role+'/'+n]=json.loads(f.read_bytes())
print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
 fs={pool.submit(remote,j+'-corrected-fresh-check',ip,s.replace('PAYLOAD',repr(dict(base=b,job=j)))):j for ip,b,j in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:4500])
  except Exception as e:print(fs[f],repr(e))
