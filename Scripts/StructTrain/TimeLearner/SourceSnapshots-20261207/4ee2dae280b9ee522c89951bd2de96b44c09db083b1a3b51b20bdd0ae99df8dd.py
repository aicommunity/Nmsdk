from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor');j='m40-inhibition-classicns-both-recognition-20261203-r2';O=B/'readbacks'/j;r={}
for R in (O,B/'readbacks'/(j+'-conversion')):
 if R.exists():
  row={}
  for n in ('failure.json','terminal.json','progress.json','worker.log'):
   p=R/n
   if p.exists():row[n]=json.loads(p.read_bytes())if n.endswith('.json')else p.read_text('utf8',errors='replace')[-2000:]
  r[str(R)]=row
print(json.dumps(r))
'''
r=remote('M40-first-inhibition-actual-check','17',s);(T/'tl-M40-first-inhibition-actual-check-20261203.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r)[:5000])
