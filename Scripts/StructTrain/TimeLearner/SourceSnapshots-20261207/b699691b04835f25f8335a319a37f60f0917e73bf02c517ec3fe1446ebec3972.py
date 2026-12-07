import sys,os,json,concurrent.futures,datetime
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
scripts={'17':'''import json,subprocess
from pathlib import Path
B=Path('/media/user/Data/TimeLearnerRefactor');j='M40-classic-source-routing-full-SDK-20261204-r1';O=B/'readbacks'/j;H=Path('/home/user/TimeLearnerSdkBuilds/classic-source-routing-20261204-r1')
r=dict(job=j,parent=subprocess.run(['systemctl','--user','show','tl-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result'],capture_output=True,text=True).stdout)
for n in ['terminal.json','failure.json','configure-result.json','build-result.json']:
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
p=H/'logs/build.log'
if p.exists():r['build_tail']=p.read_text(errors='replace')[-2500:]
print(json.dumps(r))
''','12':'''import json,sys,subprocess
from pathlib import Path
sys.path.insert(0,'/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204')
from Scripts.StructTrain.TimeLearner.contained_process import inspect
j='Jump12-matched-ClassicRs-legacy-frozen8-20261204-r1';B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/j;W=Path('/home/user/TimeLearnerCadenceOutputs')/j
r=dict(job=j,parent=subprocess.run(['systemctl','--user','show','tl-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result'],capture_output=True,text=True).stdout)
for n in ['terminal.json','failure.json','final-closure.json']:
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
r['phases']={}
for name in ['baseline','confirmation','Test']:
 p=O/(name+'-metrics.json')
 if p.exists():r['phases'][name]=json.loads(p.read_bytes())['pooled_counts']
 g=W/name/'process/contained'
 if (g/'owned-unit.json').is_file():r[name+'_owned_state']=inspect(g)
print(json.dumps(r))
'''}
def run(item):
 ip,s=item;r=remote('routing-science-current-'+ip+'-20261204',ip,s,timeout=50);(T/('tl-routing-science-current-'+ip+'-20261204.json')).write_text(json.dumps(r,indent=2),'utf8')
 if ip=='12':
  out={k:v for k,v in r.items()if k in ['job','parent','phases','failure.json']}
  for n in ['baseline','confirmation','Test']:
   if n+'_owned_state'in r:
    x=r[n+'_owned_state'];out[n+'_kernel']={k:x[k]for k in ['all_processes_closed','reason']};out[n+'_kernel']['state']={k:x['state'].get(k)for k in ['MainPID','ActiveState','InvocationID']}
  if 'terminal.json'in r:
   t=r['terminal.json'];out['terminal']={k:v for k,v in t.items()if k!='phases'};out['result_phases']={k:dict(counts=v['metrics']['pooled_counts'],lags=v['target_spike_lags_from_last_input'])for k,v in t['phases'].items()}
 else:out=r
 return dict(ip=ip,result=out)
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for r in ex.map(run,scripts.items()):print(json.dumps(r))
