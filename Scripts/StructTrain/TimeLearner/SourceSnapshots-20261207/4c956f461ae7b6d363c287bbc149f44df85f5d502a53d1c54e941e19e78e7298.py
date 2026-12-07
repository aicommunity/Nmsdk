from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,hashlib
B=Path('C:/Projects/TimeLearnerWorker');q=json.loads((B/'controls/classic-nsgen-cap32-robustness-win14-20261130-r3/request.json').read_bytes());print(json.dumps(q))
'''
print(json.dumps(remote('Win14-Rs-runtime-from-closed-control','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'))[:14000])
s=r'''from pathlib import Path
import base64,hashlib,json
D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Cold-mode-matrix-Rs-quota-fr1392/candidate-Classic-Rs/native');files={}
for name in ['job.json','initial-state.json']:
 raw=(D/name).read_bytes();files[name]=dict(data=base64.b64encode(raw).decode(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),path=str(D/name))
j=json.loads((D/'job.json').read_bytes());print(json.dumps(dict(files=files,budgets={k:j['configuration'].get(k)for k in ['maximum_wall_seconds','maximum_model_seconds','duration','maximum_samples']},ticks=j['maximum_model_ticks'])))
'''
v=remote('Rs-cold-original-controls11','11',s);D=T/'Rs-cold-original-controls11-20261130';D.mkdir(exist_ok=False)
for name,r in v['files'].items():
 raw=base64.b64decode(r['data'],validate=True);assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];(D/name).write_bytes(raw);r.pop('data')
(D/'origin.json').write_text(json.dumps(v,indent=2)+chr(10),'utf8');print(json.dumps(v))
