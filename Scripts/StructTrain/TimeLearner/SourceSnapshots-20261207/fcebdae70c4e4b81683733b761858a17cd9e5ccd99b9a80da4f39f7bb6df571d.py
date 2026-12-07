from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,collections
P=Path('C:/Projects/TimeLearnerWorker/jobs/classic-rs-traversal-matched-cold-pair-win14-20261130/round-robin/train/native/train_stopped_summary.json');v=json.loads(P.read_bytes());out=dict(keys=list(v),small={k:x for k,x in v.items()if len(str(x))<4000},large={k:(list(x)if type(x)is dict else len(x)if type(x)is list else type(x).__name__)for k,x in v.items()if len(str(x))>=4000});print(json.dumps(out))
'''
print(json.dumps(remote('Win14-Rs-roundrobin-summary-fields','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'))[:13000])
