from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
cfg=[('4','python3','/home/user/Nmsdk-experiments','Worker4-inhibition-NextRs-SegEINs-independent40-gallery80-20261203-r1'),('11','python3','/home/user/timelearner-refactor','Elder-inhibition-ClassicNs-SegEI-retained-full-audit-20261203-r1'),('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8','C:/Projects/TimeLearnerWorker','win14-inhibition-branchns-preinh-both-recognition-20261203-r1'),('8','C:/Python313/python.exe -X utf8','D:/Projects/TimeLearnerWorker','win8-inhibition-branchrs-segei-recognition-20261203-r1'),('17','python3','/media/user/Data/TimeLearnerRefactor','M40-inhibition-Classic-Ns-Preinh2_5-both-20261203-r1')]
script=r'''from pathlib import Path
import json,os,subprocess,datetime
B=Path(CONFIG['base']);j=CONFIG['job'];out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for R in [B/'readbacks'/j,B/'controls'/j,B/'controls'/(j+'-prepare'),B/'jobs'/j,B/'jobs'/(j+'-audit')]:
 if not R.is_dir():continue
 row={}
 for name in ['terminal.json','failure.json','bootstrap-failure.json','progress.json','owner.json','prepared-recognition.json','audit-controls.json','audit-child.json']:
  p=R/name
  if p.is_file():row[name]=json.loads(p.read_bytes())
 for name in ['worker.log','reader.log','controller.log','bootstrap.log','audit.stderr.log']:
  p=R/name
  if p.is_file():row[name]=p.read_text('utf8',errors='replace')[-2000:]
 out[str(R)]=row
if os.name!='nt':out['unit']=subprocess.check_output(['systemctl','--user','show','tl-'+j,'-p','MainPID','-p','ActiveState','-p','SubState','-p','MemoryCurrent'],text=True)
print(json.dumps(out))
'''
def one(c):
 ip,py,b,j=c;r=remote('accepted-order-followup-'+ip,ip,'CONFIG='+repr(dict(base=b,job=j))+'\n'+script,py=py)
 (T/('tl-accepted-order-followup-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2)+'\n','utf8')
 return dict(ip=ip,unit=r.get('unit'),records={k:{a:(v if a!='terminal.json'else{x:y for x,y in v.items()if x not in ('baselines','proposals','confirmations','source_closure','catalogue','objects','cases')}) for a,v in x.items()}for k,x in r.items()if isinstance(x,dict)})
with concurrent.futures.ThreadPoolExecutor(max_workers=5)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfg]):
  try:print(json.dumps(f.result())[:6000],flush=True)
  except Exception as e:print(json.dumps(dict(error=repr(e))),flush=True)
