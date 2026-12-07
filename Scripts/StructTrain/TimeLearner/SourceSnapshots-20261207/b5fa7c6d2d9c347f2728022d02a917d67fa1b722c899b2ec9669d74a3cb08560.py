from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
cfg=[('12','/home/user/Nmsdk-experiments','Jump12-L8-complete-available-primary-publish-20261203-r2'),('17','/media/user/Data/TimeLearnerRefactor','m40-inhibition-classicns-both-recognition-20261203-r3'),('11','/home/user/timelearner-refactor','Elder-inhibition-ClassicNs-NextSeg-retained-full-audit-20261203-r1')]
s='''from pathlib import Path
import json
B=Path(BASE);O=B/'readbacks'/JOB;r={}
for n in ('failure.json','terminal.json','progress.json','baseline-result.json','frozen-test-result.json'):
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
for p in O.glob('*-source-manifest.json'):
 m=json.loads(p.read_bytes());r[p.name]=dict(roots=len(m['roots']),files=sum(len(x['files'])for x in m['roots']),bytes=sum(v['bytes']for x in m['roots']for v in x['files'].values()),links=sum(len(x['links'])for x in m['roots']))
print(json.dumps(r))
'''
def one(c):
 ip,b,j=c;r=remote('accepted-final-stage2-'+ip,ip,s.replace('BASE',repr(b)).replace('JOB',repr(j)));(T/('tl-accepted-final-stage2-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2),'utf8')
 if ip=='17'and'terminal.json'in r:
  v=r['terminal.json'];r['terminal.json']={k:x for k,x in v.items()if k!='proposal'}
 return ip,r
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfg]):
  try:print(json.dumps(f.result())[:6000])
  except Exception as e:print(repr(e))
