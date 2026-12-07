from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
cfgs=[('14','C:/Projects/TimeLearnerWorker','win14-inhibition-branchns-nextseg-recognition-20261203-r1','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),('8','D:/Projects/TimeLearnerWorker','win8-inhibition-branchrs-both-recognition-20261203-r1','C:/Python313/python.exe -X utf8'),('11','/home/user/timelearner-refactor','Elder-inhibition-ClassicRs-retained-Train-full-audit-20261203-r1','python3')]
s='''from pathlib import Path
import json
B=Path(BASE);j=JOB;r={}
for R in [B/'controls'/j,B/'controls'/(j+'-prepare'),B/'jobs'/j,B/'jobs'/(j+'-audit'),B/'readbacks'/j]:
 if not R.exists():continue
 row={}
 for n in ('progress.json','terminal.json','failure.json','bootstrap-failure.json','prepared-recognition.json','admission.json','audit-controls.json'):
  p=R/n
  if p.is_file():row[n]=json.loads(p.read_bytes())
 for n in ('bootstrap.log','worker.log','audit.stderr.log'):
  p=R/n
  if p.is_file():row[n]=p.read_text('utf8',errors='replace')[-2000:]
 row['top']=[p.name for p in R.iterdir()][:30];r[str(R)]=row
print(json.dumps(r))
'''
def one(c):
 ip,b,j,py=c;r=remote('accepted-current-'+ip,ip,s.replace('BASE',repr(b)).replace('JOB',repr(j)),py=py);(T/('tl-accepted-current-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2),'utf8')
 brief={}
 for k,v in r.items():
  brief[k]={a:(vv if a!='terminal.json'else {kk:val for kk,val in vv.items()if kk not in ('proposals','baselines','confirmations','tests')})for a,vv in v.items()if a!='top'}
 return ip,brief
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfgs]):
  try:print(json.dumps(f.result()))
  except Exception as e:print(repr(e))
