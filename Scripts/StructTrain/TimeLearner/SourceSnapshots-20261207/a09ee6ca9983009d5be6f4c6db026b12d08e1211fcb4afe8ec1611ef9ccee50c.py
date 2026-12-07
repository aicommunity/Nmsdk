from tl_remote_api_20261130 import *
import concurrent.futures
rows=[('14','C:/Projects/TimeLearnerWorker','classic-rs-roundrobin-q4-cold-win14-20261130','windows','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'),('4','/home/user/Nmsdk-experiments','Win14-ClassicRs-roundrobin-cold-independent-full-audit4-20261130-r2','linux','python3'),('11','/home/user/timelearner-refactor','rs-candidate-short-continuous-target-first-elder11-20261130','linux','python3')]
s=r'''from pathlib import Path
import json,shutil,datetime
p=PAYLOAD;B=Path(p['base']);O=B/('jobs'if p['os']=='windows'else'readbacks')/p['job'];C=B/('controls'if p['os']=='windows'else'requests')/p['job'];out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),free_gib=round(shutil.disk_usage(B).free/1024**3,3))
for base,role in [(C,'control'),(O,'output')]:
 for n in ['terminal.json','failure.json','progress.json','dependency-acceptance.json']:
  f=base/n
  if f.is_file():out[role+'/'+n]=json.loads(f.read_bytes())
print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as pool:
 fs={pool.submit(remote,j+'-status-after-queue',ip,s.replace('PAYLOAD',repr(dict(base=b,job=j,os=o))),py=py):j for ip,b,j,o,py in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:6000])
  except Exception as e:print(fs[f],repr(e))
