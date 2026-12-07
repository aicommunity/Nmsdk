from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
cfg=[('17','/media/user/Data/TimeLearnerRefactor','m40-inhibition-classicns-both-recognition-20261203-r1','python3'),('12','/home/user/Nmsdk-experiments','Jump12-L8-real-confirmation-and-frozen-Test16-20261203-r1','python3')]
s='''from pathlib import Path
import json
B=Path(BASE);j=JOB;O=B/'readbacks'/j;r={}
for n in ('failure.json','terminal.json','progress.json','baseline-result.json','threshold-proposal.json','confirmation-result.json','frozen-test-result.json'):
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
print(json.dumps(r))
'''
def one(c):
 ip,b,j,py=c;r=remote('accepted-final-native-'+ip,ip,s.replace('BASE',repr(b)).replace('JOB',repr(j)),py=py);(T/('tl-accepted-final-native-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2),'utf8')
 return ip,{k:({kk:vv for kk,vv in v.items()if kk!='rows'}if k=='threshold-proposal.json'else v)for k,v in r.items()}
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfg]):
  try:print(json.dumps(f.result())[:6000])
  except Exception as e:print(repr(e))
