from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
probes={
'14':('C:/Projects/TimeLearnerWorker','win14-inhibition-branchns-both-recognition-20261203-r1','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),
'4':('/home/user/Nmsdk-experiments','Worker4-BranchNs-Cpair-independent48-gallery96-20261203-r1','python3'),
'12':('/home/user/Nmsdk-experiments','Jump12-L8-real-confirmation-and-frozen-Test16-20261203-r1','python3'),
'17':('/media/user/Data/TimeLearnerRefactor','M40-inhibition-Classic-Ns-Gen-nextseg-20261203-r1','python3')}
script='''from pathlib import Path
import json,subprocess
B=Path(BASE);job=JOB;roots=[B/'controls'/job,B/'jobs'/job,B/'readbacks'/job]
if WINDOWS:roots+=[B/'controls'/(job+'-prepare')]
report={}
for R in roots:
 if not R.exists():continue
 row={}
 for n in ('progress.json','terminal.json','result.json','failure.json','bootstrap-failure.json','prepared-recognition.json','declaration-tests.json','process/result.json','recognition-result.json','completion.json'):
  p=R/n
  if p.is_file():
   try:row[n]=json.loads(p.read_bytes())
   except Exception as e:row[n]=repr(e)
 for n in ('bootstrap.log','worker.log','stderr.log'):
  p=R/n
  if p.is_file():row[n]=p.read_text('utf8',errors='replace')[-2500:]
 row['top_files']=[p.name for p in R.iterdir()][:40];report[str(R)]=row
print(json.dumps(report,ensure_ascii=False))
'''
def one(item):
 ip,(B,j,py)=item;s=script.replace('BASE',repr(B)).replace('JOB',repr(j)).replace('WINDOWS',repr(ip=='14'));r=remote('accepted-resume-'+ip,ip,s,py=py,timeout=55);(T/('tl-accepted-resume-'+ip+'-20261203.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8');return ip,r
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,x)for x in probes.items()]):
  try:
   ip,r=f.result();print(json.dumps(dict(ip=ip,report=r),ensure_ascii=False))
  except Exception as e:print(repr(e))
