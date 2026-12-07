from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,collections
D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner');rows=[]
for case in ['candidate-Classic-Rs','baseline-Classic-Rs']:
 A=D/'Elder-closed-quota-six-full-primary-audit-20261130-r3'/(case+'-production-audit.json');a=json.loads(A.read_bytes());N=D/'Cold-mode-matrix-Rs-quota-fr1392'/case/'native';selected=[(p.name,p.stat().st_size)for p in N.iterdir()if p.is_file()and any(s in p.name for s in ['job','summary','configuration','event','history'])];small={}
 for name,size in selected:
  if size<1000000:
   try:
    v=json.loads((N/name).read_bytes());small[name]=dict(keys=list(v)if isinstance(v,dict)else type(v).__name__,excerpt=str(v)[:900])
   except Exception as e:small[name]=repr(e)
 rows.append(dict(case=case,audit_keys=list(a),audit_groups_example=str(a.get('groups',a.get('probes')))[:3500],native_files=selected,small=small))
print(json.dumps(rows))
'''
print(json.dumps(remote('Rs-Train-input-history-scope11','11',s))[:16000])
