from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
p=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-closed-quota-six-full-primary-audit-20261130-r3/candidate-Classic-Rs-production-audit.json');a=json.loads(p.read_bytes());print(json.dumps(dict(fields={k:v for k,v in a.items()if k!='training_audit'},training_audit_keys=list(a['training_audit']),training_audit_head={k:v for k,v in a['training_audit'].items()if k in ['kind','validity','reason','training_outcome','model_revision','schema_version','history_complete','valid','source_history_verified']})))
'''
print(json.dumps(remote('Elder-actual-audit-contract','11',s)))
