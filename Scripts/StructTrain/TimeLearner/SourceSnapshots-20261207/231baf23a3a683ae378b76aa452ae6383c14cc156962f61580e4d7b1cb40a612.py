from pathlib import Path
import sys,os,json,datetime,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
S12=r'''
from pathlib import Path
import json,subprocess,datetime
job='classic-rs-cold32-snapshot-r6-jump12-20261202';O=Path('/home/user/Nmsdk-experiments/readbacks')/job;N=O/'train/native'
r={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'unit':subprocess.check_output(['systemctl','--user','show','timelearner-'+job,'-p','MainPID','-p','LoadState','-p','ActiveState','-p','InvocationID'],text=True),'raw_trials':len(list(N.glob('raw-trial-*.json'))),'physical_snapshots':[p.name for p in N.glob('*physical*')],'Native_process':subprocess.run(['ps','-p','864357','-o','pid,ppid,etime,pcpu,rss,args'],capture_output=True,text=True).stdout}
for f in ('terminal.json','failure.json','progress.json'):
 p=O/f
 if p.exists():r[f]=json.loads(p.read_bytes())
print(json.dumps(r))
'''
S8=r'''
from pathlib import Path
import json,sys,datetime
B=Path('D:/Projects/TimeLearnerWorker');sys.path.insert(0,str(B/'source-report-cache-timing-4188fa7749db-20261201'))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.runtime import file_record
api,k=_kernel();O=B/'jobs/win8-fast3-retained2-recognition-20261203';r={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'phase_results':{},'current_owners':[],'written_trials':{}}
for f in ('progress.json','terminal.json','failure.json','owner.json'):
 p=(O if f in ('terminal.json','failure.json') else B/'controls/win8-fast3-retained2-recognition-20261203')/f
 if p.exists():r[f]=json.loads(p.read_bytes())
if 'owner.json'in r:r['main_identity_live']=live(api,k,r['owner.json'])
for role in ('Classic-Rs-2000Hz','Branch-Rs-2000Hz'):
 for phase in ('baseline','confirmation','Test'):
  D=O/(role+'-'+phase);r['written_trials'][role+'/'+phase]=len(list((D/'native').glob('trial-*.json')))
  p=D/'terminal.json'
  if p.exists():r['phase_results'][role+'/'+phase]={'record':file_record(p),'terminal':json.loads(p.read_bytes())}
  p=D/'process/owned-process.json'
  if p.exists():
   d=json.loads(p.read_bytes());r['current_owners'].append({'path':str(p),'pid':d['pid'],'live_now':live(api,k,d)})
print(json.dumps(r))
'''
def call(ip,s,py):
 r=remote('accepted-completion-current-'+ip+'-20261203',ip,s,py=py,timeout=50)
 (T/('tl-accepted-completion-current-'+ip+'-20261203.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
 return ip,r
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for ip,r in ex.map(lambda x:call(*x),[('12',S12,'python3'),('8',S8,'C:/Python313/python.exe')]):
  if ip=='12':print(json.dumps({'worker':ip,'UTC':r['UTC'],'raw_trials':r['raw_trials'],'snapshots':r['physical_snapshots'],'terminal':r.get('terminal.json'),'Native':r['Native_process'][:130]}))
  else:print(json.dumps({'worker':ip,'UTC':r['UTC'],'progress':r.get('progress.json'),'phases':{p:v['terminal']['counts']for p,v in r['phase_results'].items()},'owners':r['current_owners']}))
