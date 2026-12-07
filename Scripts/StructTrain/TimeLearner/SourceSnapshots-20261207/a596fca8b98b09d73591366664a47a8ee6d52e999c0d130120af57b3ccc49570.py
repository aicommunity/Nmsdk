from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,collections
D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner');rows=[]
for case in ['candidate-Classic-Rs','baseline-Classic-Rs']:
 p=D/'Elder-closed-quota-six-full-primary-audit-20261130-r3'/(case+'-production-audit.json');a=json.loads(p.read_bytes());t=a['training_audit']['source_audit'];groups=t['composite_measurements']['groups'];counts=collections.Counter((g['purpose'],g['input_index'],g['consumed'])for g in groups);sequence=[dict(ordinal=i,purpose=g['purpose'],input_index=g['input_index'],consumed=g['consumed'])for i,g in enumerate(groups)];rows.append(dict(case=case,source_audit_file=dict(path=str(p),bytes=p.stat().st_size),counts=[dict(purpose=k[0],input_index=k[1],consumed=k[2],groups=v)for k,v in counts.items()],sequence=sequence,summary=t['summary']))
print(json.dumps(rows))
'''
v=remote('Rs-Train-group-traversal11','11',s)
for row in v:
 print(json.dumps({k:v for k,v in row.items()if k!='sequence'})[:7800]);print('sequence',[(x['ordinal'],x['purpose'],x['input_index'])for x in row['sequence']])
