from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('C:/Projects/TimeLearnerWorker');O=B/'jobs/classic-rs-traversal-matched-cold-pair-win14-20261130/round-robin';out={}
for name in ['terminal.json','train/process-result.json','train/native/execution.json']:
 p=O/name
 if p.is_file():out[name]=json.loads(p.read_bytes())
N=O/'train/native';out['files']=[dict(name=p.name,bytes=p.stat().st_size)for p in N.iterdir()if p.is_file()and not p.name.endswith('.csv')and not'_trial_'in p.name];print(json.dumps(out))
'''
v=remote('Win14-Rs-roundrobin-closed-half','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe');print(json.dumps(v)[:9500])
