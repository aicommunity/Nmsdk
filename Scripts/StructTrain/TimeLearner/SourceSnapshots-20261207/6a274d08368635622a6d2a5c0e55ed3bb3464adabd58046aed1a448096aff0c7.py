import sys,os,json,subprocess
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,subprocess
from pathlib import Path
j='M40-legacy-growth-routing-original-reproduction-20261204-r2';O=Path('/media/user/Data/TimeLearnerRefactor/readbacks')/j;W=Path('/home/user/TimeLearnerCadenceOutputs')/j
r=dict(job=j,parent=subprocess.run(['systemctl','--user','show','tl-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result'],capture_output=True,text=True).stdout)
for n in ['terminal.json','failure.json','final-closure.json']:
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
p=W/'regression/process/contained/owned-unit.json'
if p.exists():
 b=json.loads(p.read_bytes());r['native_kernel']=subprocess.run(['systemctl','--user','show',b['unit']+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],capture_output=True,text=True).stdout
print(json.dumps(r))
'''
r=remote('legacy-growth-original-reproduction-r2-check-20261204','17',s,timeout=45);(T/'tl-legacy-growth-original-reproduction-r2-check-20261204.json').write_text(json.dumps(r,indent=2),'utf8')
out={k:v for k,v in r.items()if k!='terminal.json'and k!='final-closure.json'}
if 'terminal.json'in r:
 t=r['terminal.json'];out['terminal']={k:v for k,v in t.items()if k!='cases'};out['cases']=[dict(mode=x['normalization'],checkpoints=len(x['witnesses']),last=x['witnesses'][-1])for x in t['cases']]
if 'final-closure.json'in r:out['closed']=r['final-closure.json']['all_processes_closed']
print(json.dumps(out))
