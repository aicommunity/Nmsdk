import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
p=json.loads((T/'tl-routing-full-SDK-prepared-20261204.json').read_bytes());D=Path(p['control_directory']);q=json.loads((D/'request.json').read_bytes())
s='''import json,shutil,sys,subprocess
from pathlib import Path
H=Path(HOME_ROOT);assert not H.exists();B=Path('/media/user/Data/TimeLearnerRefactor');sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.contained_process import inspect
G=Path('/home/user/TimeLearnerCadenceOutputs/M40-legacy-growth-routing-original-reproduction-20261204-r2/regression/process/contained');assert inspect(G)['all_processes_closed']
assert shutil.disk_usage('/home/user').free>=35*1024**3
H.mkdir();print(json.dumps(dict(prepared=str(H),free=shutil.disk_usage(H).free,old_regression_closed=True)))
'''.replace('HOME_ROOT',repr(q['home_root']))
r=remote('corrected-routing-SDK-prelaunch-20261204','17',s,timeout=45);(T/'tl-routing-full-SDK-prelaunch-20261204.json').write_text(json.dumps(r,indent=2),'utf8')
r=control_dispatch('17',q['registry_root'],q['job_id'],D,memory=11*1024**3,wall=26000,transport_timeout=55,cpu_quota_percent=200);(T/(q['job_id']+'-dispatch.json')).write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(dict(job=q['job_id'],dispatch=r)))
