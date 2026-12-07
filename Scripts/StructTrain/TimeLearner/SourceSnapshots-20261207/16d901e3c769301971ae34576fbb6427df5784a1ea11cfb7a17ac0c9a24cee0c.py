from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('C:/Projects/TimeLearnerWorker');rows=[]
for p in [B/'controls/classic-nsgen-cap32-win14-actual-test-20261130-frozen-test',B/'jobs/classic-nsgen-cap32-robustness-win14-20261130-r3-cadence-long-r0-reset/process']:
 rows.append(dict(path=str(p),exists=p.exists(),files=[x.name for x in p.iterdir()]if p.is_dir()else[]))
p=B/'jobs/classic-nsgen-cap32-robustness-win14-20261130-r3-cadence-long-r0-reset/process/runtime.json'
if p.is_file():
 v=json.loads(p.read_bytes());rows.append(dict(runtime_path=str(p),runtime_keys=list(v),source_closure=v['source_closure'],executable=v['executable']))
print(json.dumps(rows))
'''
print(json.dumps(remote('Win14-runtime-observed-paths','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'))[:6500])
