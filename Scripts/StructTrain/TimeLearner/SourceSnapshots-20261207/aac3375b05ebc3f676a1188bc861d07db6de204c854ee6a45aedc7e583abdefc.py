from pathlib import Path
import os,sys,json,concurrent.futures,datetime
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
jobs={
 '17':('/media/user/Data/TimeLearnerRefactor',['M40-inhibition-BranchNs-Off-retained-recognition-20261203-r3']),
 '12':('/home/user/Nmsdk-experiments',['Jump12-inhibition-ClassicRs-Off-retained-recognition-20261203-r1','Jump12-inhibition-BranchRs-Off-retained-recognition-20261203-r1']),
 '11':('/home/user/timelearner-refactor',['Elder-inhibition-ClassicNs-NextSeg-SegEI-Train-primaries-20261203-r2','Elder-inhibition-Classic-Preinh-Train-primaries-20261203-r1']),
 '4':('/home/user/Nmsdk-experiments',['Worker4-ClassicNs-NextSeg-SegEI-Train-independent-reader-20261203-r1'])}
body='''from pathlib import Path
import json,subprocess,datetime,shutil
B=Path(CONFIG['base']);r={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_home_GiB':shutil.disk_usage(str(Path.home())).free/1024**3}
for j in CONFIG['jobs']:
 O=B/'readbacks'/j;v={}
 for n in ('terminal.json','failure.json','progress.json','owner.json'):
  p=O/n
  if p.is_file():v[n]=json.loads(p.read_bytes())
 p=B/'requests'/j/'request.json'
 if p.is_file():
  import hashlib
  v['request_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
 v['unit']=subprocess.check_output(['systemctl','--user','show','tl-'+j,'-p','MainPID','-p','ActiveState','-p','SubState','-p','Result'],text=True)
 r[j]=v
print(json.dumps(r))
'''
def one(ip,item):
 b,js=item
 try:
  r=remote('user-status-'+ip,ip,'CONFIG='+repr({'base':b,'jobs':js})+'\n'+body,timeout=55)
  (T/('tl-user-status-'+ip+'-20261203.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8')
  summary={}
  for j,v in r.items():
   if not isinstance(v,dict):continue
   t=v.get('terminal.json',{})
   summary[j]={'unit':v.get('unit'),'progress':v.get('progress.json'),'failure':v.get('failure.json'),'terminal_keys':list(t),'terminal_summary':{k:x for k,x in t.items() if k in ('execution','validity','all_Native_groups_closed','training_outcome','complete_observations','case_count','cases','members','expanded_bytes','compressed_bytes')},'Test':t.get('Test')}
  return {'ip':ip,'UTC':r.get('UTC'),'free_home_GiB':r.get('free_home_GiB'),'jobs':summary}
 except Exception as e:return {'ip':ip,'error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,ip,item)for ip,item in jobs.items()]):print(json.dumps(f.result(),ensure_ascii=False),flush=True)
