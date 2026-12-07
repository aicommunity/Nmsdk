from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
cfg=[('14','C:/Projects/TimeLearnerWorker','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',['win14-inhibition-branchns-nextseg-recognition-20261203-r2','win14-inhibition-retained-scientific-primary-20261203-r1']),('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe -X utf8',['win8-inhibition-branchrs-both-recognition-20261203-r2','win8-inhibition-retained-scientific-primary-20261203-r1'])]
s='''from pathlib import Path
import json
B=Path(BASE);r={}
for j in JOBS:
 d={}
 for area,suffix in [('jobs',''),('controls','-prepare'),('controls','')]:
  P=B/area/(j+suffix)
  for n in ('terminal.json','failure.json','bootstrap-failure.json','prepared-archive.json','admission.json','prepared-recognition.json','progress.json'):
   p=P/n
   if p.is_file():d[area+suffix+'/'+n]=json.loads(p.read_bytes())
 r[j]=d
print(json.dumps(r))
'''
def one(c):
 ip,b,py,j=c;r=remote('accepted-final-stage-'+ip,ip,s.replace('BASE',repr(b)).replace('JOBS',repr(j)),py=py);(T/('tl-accepted-final-stage-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2),'utf8')
 brief={}
 for k,v in r.items():
  brief[k]={}
  for n,value in v.items():
   if 'terminal'in n and 'tests'in value:brief[k][n]=dict(execution=value['execution'],tests={kk:vv['counts']for kk,vv in value['tests'].items()},proposals={kk:vv['status']for kk,vv in value['proposals'].items()},closed=value['all_native_groups_closed'])
   else:brief[k][n]=value
 return ip,brief
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfg]):
  try:print(json.dumps(f.result()))
  except Exception as e:print(repr(e))
