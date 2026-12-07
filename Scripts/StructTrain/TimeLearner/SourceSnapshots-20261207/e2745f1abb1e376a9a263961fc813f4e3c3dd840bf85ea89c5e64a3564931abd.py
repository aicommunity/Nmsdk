import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,sys,subprocess
from pathlib import Path
sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.contained_process import inspect
j='M40-legacy-growth-routing-original-reproduction-20261204-r2';O=Path('/media/user/Data/TimeLearnerRefactor/readbacks')/j;W=Path('/home/user/TimeLearnerCadenceOutputs')/j/'regression'
r=dict(parent=subprocess.run(['systemctl','--user','show','tl-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result'],capture_output=True,text=True).stdout)
for n in ['terminal.json','failure.json','final-closure.json']:
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
p=W/'process/contained/owned-unit.json'
if p.exists():r['native_kernel']=inspect(p.parent)
r['checkpoints']={}
for mode in ['Ns','Rs']:
 a=[]
 for p in (W/'native/legacy-growth-routing'/mode).glob('routing-*.json'):
  x=json.loads(p.read_bytes());a.append(dict(name=p.name,time=x['model_time'],valid=x['identity']['valid'],extra=x['extra'],diagnostics=x['identity']['diagnostics']))
 r['checkpoints'][mode]=a
print(json.dumps(r))
'''
r=remote('legacy-growth-R2-actual-native-state-20261204','17',s,timeout=45);(T/'tl-legacy-growth-R2-actual-native-state-20261204.json').write_text(json.dumps(r,indent=2),'utf8')
out={k:v for k,v in r.items()if k not in ['native_kernel','final-closure.json']}
if 'native_kernel'in r:out['actual_native']={k:r['native_kernel'][k]for k in ['all_processes_closed','reason']};out['actual_native']['state']=r['native_kernel']['state']
if 'final-closure.json'in r:out['controller_closed']=r['final-closure.json']['all_processes_closed']
print(json.dumps(out))
