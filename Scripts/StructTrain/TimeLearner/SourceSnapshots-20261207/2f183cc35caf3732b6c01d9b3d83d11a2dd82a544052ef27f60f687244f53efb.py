from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner');rows=[]
for case in ['candidate-Classic-Rs','baseline-Classic-Rs']:
 a=json.loads((D/'Elder-closed-quota-six-full-primary-audit-20261130-r3'/(case+'-production-audit.json')).read_bytes());t=a['training_audit']['source_audit'];n=D/'Cold-mode-matrix-Rs-quota-fr1392'/case/'native';p=n/'train_stopped_trial_1.json';v=json.loads(p.read_bytes());rows.append(dict(case=case,source_audit_keys=list(t),source_audit_excerpt=str(t)[:1800],trial_keys=list(v),trial_small={k:x for k,x in v.items()if len(str(x))<4000},trial_big_keys={k:(list(x)if type(x)is dict else len(x)if type(x)is list else type(x).__name__)for k,x in v.items()if len(str(x))>=4000}))
print(json.dumps(rows))
'''
print(json.dumps(remote('Rs-Train-trial-fields11','11',s))[:19000])
