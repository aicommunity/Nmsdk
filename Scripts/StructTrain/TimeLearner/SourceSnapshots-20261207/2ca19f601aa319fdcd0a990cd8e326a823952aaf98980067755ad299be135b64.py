from pathlib import Path
import os,sys,json,concurrent.futures,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));sys.path.insert(0,str(R))
from tl_remote_api_20261130 import remote
from Scripts.StructTrain.TimeLearner.fleet_status import WORKERS,COMPUTE_WORKER_NAMES,collect
with concurrent.futures.ThreadPoolExecutor(5) as ex:
 futures={ex.submit(collect,w):w[0] for w in WORKERS if w[0] in COMPUTE_WORKER_NAMES}
 rows={name:f.result() for f,name in futures.items()}
(T/'tl-final-cycle-fleet-20261205.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
for name,v in rows.items():
 print(name,json.dumps(v,ensure_ascii=False)[:2700])
script="""from pathlib import Path
import json,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/M40-final-ClassicNs-Fast3-interrupted-source-primary-20261205-r2';v={}
for n in ('terminal.json','failure.json','catalogue.json','progress.json','owner.json'):
 p=O/n
 if p.is_file():v[n]=json.loads(p.read_bytes())
p=O/'worker.log'
if p.is_file():v['log_tail']=p.read_text('utf8')[-2500:]
v['controller']=subprocess.check_output(['systemctl','--user','show','tl-M40-final-ClassicNs-Fast3-interrupted-source-primary-20261205-r2.service','-p','MainPID','-p','InvocationID','-p','ActiveState','-p','SubState','-p','CPUUsageNSec','-p','MemoryCurrent','-p','Result'],text=True)
print(json.dumps(v))
"""
v=remote('final-ClassicNsFast-source-archive-r2-current','17',script)
(T/'tl-final-ClassicNsFast-source-archive-r2-current-20261205.json').write_text(json.dumps(v,indent=2),'utf8')
print('archive_r2',json.dumps(v)[:5200])
