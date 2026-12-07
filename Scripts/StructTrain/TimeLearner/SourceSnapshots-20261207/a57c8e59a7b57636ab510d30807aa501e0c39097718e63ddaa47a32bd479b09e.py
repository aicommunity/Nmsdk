from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('D:/Projects/TimeLearnerWorker');j='classic-rs-capacitance-matched-cold-pair-win8-20261130-r4';C=B/'controls'/j;O=B/'jobs'/j;out={}
for role,p in [('progress',C/'progress.json'),('failure',C/'failure.json'),('tests',O/'capacitance-declaration-tests.json'),('cold_graph',O/'C-On/cold-start-accepted.json'),('runtime_rebinding',O/'runtime-rebinding.json')]:
 if p.is_file():out[role]={k:v for k,v in json.loads(p.read_bytes()).items()if k!='log'}
print(json.dumps(out))
'''
print(json.dumps(remote('Win8-Rs-COn-r4-current','8',s,py='C:/Python313/python.exe'))[:3300])
