from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess,os,time
B=Path('/home/user/Nmsdk-experiments');jobs=['Worker4-ClassicNs-quarter-frozen-cadence-preflight-20261201','classic-ns-tau-cquarter-cadence32-worker4-20261201'];out=[]
for j in jobs:
 state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID','-p','CPUUsageNSec','-p','MemoryCurrent'],text=True);r=dict(job=j,state=state,files={});pid=int(next(x.split('=',1)[1]for x in state.splitlines()if x.startswith('MainPID=')))
 if pid:
  p=Path('/proc')/str(pid);f=(p/'stat').read_text().rsplit(')',1)[1].split();r['kernel']=dict(pid=pid,state=f[0],start_ticks=f[19],cpu_seconds=(int(f[11])+int(f[12]))/os.sysconf('SC_CLK_TCK'),executable=str((p/'exe').resolve(strict=True)))
 O=B/'readbacks'/j
 for n in ['terminal.json','failure.json','launch-failure.json','tests.json','source-catalogue.json','progress.json']:
  if(O/n).is_file():r['files'][n]=json.loads((O/n).read_bytes())
 out.append(r)
print(json.dumps(out))
'''
v=remote('Worker4-preflight-kernel-cycle9-20261201','4',s)
for r in v:
 for f in r['files'].values():
  if type(f)is dict:f.pop('log',None);f.pop('traceback',None)
 print(json.dumps(r))
