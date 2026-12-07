from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,hashlib,shutil
B=Path('C:/Projects/TimeLearnerWorker');q=json.loads((B/'controls/classic-nsgen-cap32-robustness-win14-20261130-r3/request.json').read_bytes());actor=B/'source-generated-catalogue-20261130';D=Path('//10.245.1.15/E/Nmsdk-StructTrainExpData/experiments/timelearner/Cold-mode-matrix-Rs-quota-fr1392/candidate-Classic-Rs/native');rows={}
for name in ['job.json','initial-state.json']:
 p=D/name;raw=p.read_bytes();rows[name]=dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
j=json.loads((D/'job.json').read_bytes());c=j['configuration'];print(json.dumps(dict(old_request=q,source_files=rows,source_job_bounds={k:c.get(k)for k in ['maximum_wall_seconds','maximum_model_seconds','duration','maximum_samples']},maximum_model_ticks=j['maximum_model_ticks'],sdk_git_head=__import__('subprocess').check_output(['git','-C',str(B/'source-tl0d-20261130'),'rev-parse','HEAD'],text=True).strip(),free_bytes=shutil.disk_usage(B).free)))
'''
v=remote('Win14-Rs-roundrobin-native-scope','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe');print(json.dumps(v)[:11000])
