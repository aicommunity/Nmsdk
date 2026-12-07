from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
cfg=[('12','/home/user/Nmsdk-experiments','Jump12-L8-real-confirmation-and-frozen-Test16-20261203-r1','python3'),('17','/media/user/Data/TimeLearnerRefactor','m40-inhibition-classicns-both-recognition-20261203-r3','python3'),('11','/home/user/timelearner-refactor','Elder-inhibition-ClassicNs-NextSeg-retained-full-audit-20261203-r1','python3')]
s='''from pathlib import Path
import json
B=Path(BASE);j=JOB;O=B/'readbacks'/j;r={}
for R in [O,B/'readbacks'/(j+'-conversion')]:
 if not R.exists():continue
 row={}
 for n in ('failure.json','terminal.json','progress.json','baseline-result.json','confirmation-result.json','frozen-test-result.json'):
  p=R/n
  if p.exists():row[n]=json.loads(p.read_bytes())
 r[str(R)]=row
print(json.dumps(r))
'''
def one(c):
 ip,b,j,py=c;r=remote('accepted-completion-'+ip,ip,s.replace('BASE',repr(b)).replace('JOB',repr(j)),py=py);(T/('tl-accepted-completion-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2),'utf8');return ip,r
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfg]):
  try:print(json.dumps(f.result())[:6800])
  except Exception as e:print(repr(e))
