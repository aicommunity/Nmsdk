from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
cfg=[('14','C:/Projects/TimeLearnerWorker','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe -X utf8')]
s='''from pathlib import Path
import json
B=Path(BASE);j='win'+IP+'-inhibition-retained-scientific-primary-20261203-r2';r={}
for R in (B/'jobs'/j,B/'controls'/(j+'-prepare')):
 for n in ('failure.json','terminal.json','bootstrap-failure.json','prepared-archive.json'):
  p=R/n
  if p.exists():r[str(p)]=json.loads(p.read_bytes())
print(json.dumps(r))
'''
def one(c):
 ip,b,py=c;r=remote('accepted-new-primary-terminal-'+ip,ip,s.replace('BASE',repr(b)).replace('IP',repr(ip)),py=py);(T/('tl-accepted-new-primary-terminal-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2),'utf8')
 brief={}
 for k,v in r.items():brief[k]={kk:vv for kk,vv in v.items()if kk not in('parts','source_cases')}
 return ip,brief
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfg]):
  try:print(json.dumps(f.result())[:6000])
  except Exception as e:print(repr(e))
