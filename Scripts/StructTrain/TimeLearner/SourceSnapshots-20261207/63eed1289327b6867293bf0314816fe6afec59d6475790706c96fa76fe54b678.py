from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
cfg=[('17','/media/user/Data/TimeLearnerRefactor','M40-inhibition-Classic-Rs-Gen-nextseg-20261203-r1','python3','readbacks'),('14','C:/Projects/TimeLearnerWorker','Win14-inhibition-Branch-Ns-Gen-segei-20261203-r1','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8','jobs'),('8','D:/Projects/TimeLearnerWorker','Win8-inhibition-Branch-Rs-Gen-nextseg-20261203-r1','C:/Python313/python.exe -X utf8','jobs')]
s='''from pathlib import Path
import json
B=Path(BASE);O=B/AREA/JOB;r={}
for R in [O,B/'controls'/JOB]:
 if not R.exists():continue
 row={}
 for n in ('failure.json','terminal.json','progress.json','startup-failure.json','admission.json'):
  p=R/n
  if p.exists():row[n]=json.loads(p.read_bytes())
 for n in('controller.log','worker.log'):
  p=R/n
  if p.exists():row[n]=p.read_text('utf8',errors='replace')[-2500:]
 r[str(R)]=row
print(json.dumps(r))
'''
def one(c):
 ip,b,j,py,area=c;r=remote('accepted-next-Native-state-'+ip,ip,s.replace('BASE',repr(b)).replace('AREA',repr(area)).replace('JOB',repr(j)),py=py);(T/('tl-accepted-next-Native-state-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2),'utf8');return ip,r
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfg]):
  try:print(json.dumps(f.result())[:6000])
  except Exception as e:print(repr(e))
