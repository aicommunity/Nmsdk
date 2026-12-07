from pathlib import Path
import os,sys,json,concurrent.futures,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
sys.path[:0]=[str(T),str(R)]
from tl_remote_api_20261130 import remote
from Scripts.StructTrain.TimeLearner import fleet_status
J='Jump12-final-ClassicNs-Fast3-real-confirmation-and-frozen-Test16-20261205-r1'
script=r'''
from pathlib import Path
import json,sys,subprocess
O=Path('/home/user/Nmsdk-experiments/readbacks')/JOB
v={}
for n in ('terminal.json','failure.json','progress.json','confirmation-result.json','frozen-test-result.json','reservation.json'):
 p=O/n
 if p.is_file():v[n]=json.loads(p.read_bytes())
sys.dont_write_bytecode=True
sys.path.insert(0,'/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204')
from Scripts.StructTrain.TimeLearner.contained_process import inspect
P=O/'frozen-test/process/contained'
if (P/'owned-unit.json').is_file():v['frozen_test_Native']=inspect(P)
v['controller']=subprocess.check_output(['systemctl','--user','show','tl-'+JOB+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID','-p','Result'],text=True)
print(json.dumps(v))
'''.replace('JOB',repr(J))
v=remote('final-classic-frozen-live','12',script)
(T/'tl-final-classic-frozen-live-20261205.json').write_text(json.dumps(v,indent=2),'utf8')
print('CLASSIC',json.dumps({k:w for k,w in v.items()if k not in ('confirmation-result.json','reservation.json')})[:6500])
print('CONFIRMATION_KEYS',list(v.get('confirmation-result.json',{})))
print('FLEET_MAIN',fleet_status.main(['--help']))
