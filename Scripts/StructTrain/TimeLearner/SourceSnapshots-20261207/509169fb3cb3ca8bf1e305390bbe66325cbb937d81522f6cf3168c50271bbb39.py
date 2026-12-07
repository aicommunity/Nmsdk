from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner');rows=[]
for case in ['candidate-Classic-Rs','baseline-Classic-Rs']:
 a=json.loads((D/'Elder-closed-quota-six-full-primary-audit-20261130-r3'/(case+'-production-audit.json')).read_bytes());t=a['training_audit'];n=D/'Cold-mode-matrix-Rs-quota-fr1392'/case/'native';j=json.loads((n/'job.json').read_bytes());c=j['configuration'];rows.append(dict(case=case,training_audit_keys=list(t),training_audit_values={k:v for k,v in t.items()if k not in ['groups','probes','events']and len(str(v))<8000},search=c.get('search'),config_keys=list(c),files=[p.name for p in n.iterdir()if p.is_file()][:30]))
print(json.dumps(rows))
'''
print(json.dumps(remote('Rs-Train-declared-traversal11','11',s))[:24000])
