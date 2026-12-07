from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
cfg=[('12','/home/user/Nmsdk-experiments','Jump12-inhibition-ClassicRs-NextSeg-retained-recognition-20261203-r1'),('17','/media/user/Data/TimeLearnerRefactor','M40-inhibition-Classic-Rs-Preinh2_5-both-20261203-r1'),('11','/home/user/timelearner-refactor','Elder-inhibition-ClassicNs-Preinh-retained-full-audit-20261203-r1'),('4','/home/user/Nmsdk-experiments','Worker4-inhibition-PreinhNs-SegEIRs-independent32-gallery64-20261203-r1')]
s=r'''from pathlib import Path
import json,subprocess,datetime
B=Path(CONFIG['base']);j=CONFIG['job'];O=B/'readbacks'/j;r=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for n in ['terminal.json','failure.json','progress.json','owner.json','cache-readback.json']:
 p=O/n
 if p.is_file():r[n]=json.loads(p.read_bytes())
r['unit']=subprocess.check_output(['systemctl','--user','show','tl-'+j,'-p','MainPID','-p','ActiveState','-p','MemoryCurrent'],text=True);print(json.dumps(r))
'''
def one(c):
 ip,b,j=c;r=remote('accepted-order-latest-small-'+ip,ip,'CONFIG='+repr(dict(base=b,job=j))+'\n'+s)
 (T/('tl-accepted-order-latest-small-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2)+'\n','utf8')
 return dict(ip=ip,unit=r['unit'],progress=r.get('progress.json'),failure=r.get('failure.json'),terminal={k:v for k,v in r.get('terminal.json',{}).items()if k in ['execution','validity','Test','training_outcome','complete_observations','figure_sets','cache','cache_files','full_native_Train_audit_passed']})
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfg]):
  try:print(json.dumps(f.result()),flush=True)
  except Exception as e:print(json.dumps(dict(error=repr(e))),flush=True)
