from pathlib import Path
import os,sys,json,subprocess,hashlib
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
r=json.loads((T/'tl-goal-BranchNsFast-independent-selected-20261205.json').read_bytes())
out=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-05-branch-ns-fast3-selected-qa-a1')
out.mkdir(exist_ok=True)
commands=[]
for v in r['selected']:
    dest=out/(v['label']+'.png')
    if dest.exists():
        b=dest.read_bytes();assert len(b)==v['size'] and hashlib.sha256(b).hexdigest()==v['sha256']
    else: commands.append('get "'+v['path']+'" "'+dest.as_posix()+'"')
    v['local_copy']=dest.as_posix()
if commands:
    p=subprocess.run(['sftp','-q','-b','-','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ProxyJump=user@10.245.1.12','user@10.245.1.4'],input='\n'.join(commands)+'\n',text=True,encoding='utf8',capture_output=True,timeout=55)
    if p.returncode:raise RuntimeError(p.stderr)
for v in r['selected']:
    b=Path(v['local_copy']).read_bytes();assert len(b)==v['size'] and hashlib.sha256(b).hexdigest()==v['sha256']
(T/'tl-goal-BranchNsFast-independent-selected-local-20261205.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
print('downloaded and verified',len(r['selected']),out)
b=json.loads((T/'tl-goal-only-final-ClassicNsFast-live-20261205.json').read_bytes())['Native']['binding']
s='''import sys,json
sys.path.insert(0,'/media/user/Data/TimeLearnerRefactor/operators/matched-physical-485c2ee51047-20261204')
from Scripts.StructTrain.TimeLearner.contained_process import inspect
print(json.dumps(inspect('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/M40-final-Classic-Ns-Fast3-cold-20261204-r1/train/process/contained')))
'''.replace('BINDING',repr(b))
v=remote('goal-final-ClassicNsFast-exact-Native-20261205','17',s)
(T/'tl-goal-final-ClassicNsFast-exact-Native-20261205.json').write_text(json.dumps(v,ensure_ascii=False,indent=2),'utf8')
print('M40 Native',v.get('execution'),v.get('all_processes_closed'),v.get('state',{}).get('MainPID'))
