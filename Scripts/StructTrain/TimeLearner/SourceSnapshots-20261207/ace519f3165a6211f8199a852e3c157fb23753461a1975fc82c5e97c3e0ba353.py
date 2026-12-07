import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,sys,subprocess
from pathlib import Path
sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.contained_process import inspect
j='M40-legacy-growth-routing-corrected-acceptance-20261204-r2';O=Path('/media/user/Data/TimeLearnerRefactor/readbacks')/j;W=Path('/home/user/TimeLearnerCadenceOutputs')/j
r=dict(job=j,parent=subprocess.run(['systemctl','--user','show','tl-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result'],capture_output=True,text=True).stdout)
for n in ['terminal.json','failure.json','final-closure.json']:
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
g=W/'regression/process/contained'
if (g/'owned-unit.json').is_file():r['native_kernel']=inspect(g)
print(json.dumps(r))
'''
r=remote('corrected-growth-routing-actual-state-20261204','17',s,timeout=50);(T/'tl-corrected-growth-routing-actual-state-r2-20261204.json').write_text(json.dumps(r,indent=2),'utf8')
out={k:v for k,v in r.items()if k not in ['native_kernel','final-closure.json','terminal.json']}
if 'terminal.json'in r:
 t=r['terminal.json'];out['terminal']={k:v for k,v in t.items()if k!='cases'};out['cases']=[dict(mode=x['normalization'],checkpoints=len(x['witnesses']),last=x['witnesses'][-1])for x in t['cases']]
if 'native_kernel'in r:
 x=r['native_kernel'];out['actual_native']={k:x[k]for k in ['all_processes_closed','reason']};out['actual_native']['state']={k:x['state'].get(k)for k in ['MainPID','ActiveState','InvocationID']}
if 'final-closure.json'in r:out['closed']=r['final-closure.json']['all_processes_closed']
print(json.dumps(out))
