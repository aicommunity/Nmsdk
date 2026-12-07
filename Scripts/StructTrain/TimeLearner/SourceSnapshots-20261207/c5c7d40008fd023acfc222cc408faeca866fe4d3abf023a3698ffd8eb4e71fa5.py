from tl_remote_api_20261130 import *
import concurrent.futures
rows=[('14','C:/Projects/TimeLearnerWorker','Win14-ClassicRs-roundrobin-cold-full-primary-20261130','windows','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'),('14','C:/Projects/TimeLearnerWorker','classic-rs-traversal-matched-cold-pair-win14-20261130','windows','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'),('8','D:/Projects/TimeLearnerWorker','classic-rs-capacitance-matched-cold-pair-win8-20261130-r4','windows','C:/Python313/python.exe'),('12','/home/user/Nmsdk-experiments','branch-rs-capacitance-matched-cold-pair-jump12-20261130','linux','python3'),('17','/media/user/Data/TimeLearnerRefactor','rs-baseline-short-continuous-target-first-m40-20261130','linux','python3'),('11','/home/user/timelearner-refactor','rs-candidate-short-continuous-target-first-elder11-20261130','linux','python3')]
s=r'''from pathlib import Path
import json,datetime
p=PAYLOAD;B=Path(p['base']);O=B/('jobs' if p['os']=='windows'else'readbacks')/p['job'];C=B/('controls'if p['os']=='windows'else'requests')/p['job'];out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for base,role in [(C,'control'),(O,'output')]:
 for n in ['progress.json','terminal.json','failure.json','result.json']:
  f=base/n
  if f.is_file():
   v=json.loads(f.read_bytes());out[role+'/'+n]={k:x for k,x in v.items()if k not in ['log','artifacts']and len(str(x))<6500}
print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=6)as pool:
 fs={pool.submit(remote,j+'-resume-check',ip,s.replace('PAYLOAD',repr(dict(base=b,job=j,os=o))),py=py):j for ip,b,j,o,py in rows}
 for f in concurrent.futures.as_completed(fs):
  try: print(fs[f],json.dumps(f.result(),ensure_ascii=False)[:6500])
  except Exception as e: print(fs[f],repr(e))
