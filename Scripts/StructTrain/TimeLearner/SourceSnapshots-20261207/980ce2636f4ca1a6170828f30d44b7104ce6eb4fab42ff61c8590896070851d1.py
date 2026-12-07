from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys,subprocess
B=Path('/home/user/timelearner-refactor');O=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-closed-quota-six-full-primary-audit-20261130-r3');r={}
p=O/'result.json';v=json.loads(p.read_bytes());r['result_keys']=list(v);r['cases']=[]
for row in v['cases']:
 a=json.loads((O/(row['case']+'-production-audit.json')).read_bytes());r['cases'].append(dict(case=row['case'],model=row['model_revision'],epoch=row['model_epoch'],parameters=row['parameters'],reason=row['reason'],outcome=row['training_outcome'],counters=row['counters'],audit_keys=list(a),audit_outcome=a.get('training_outcome'),audit_completed=a.get('completed_boundary')))
r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-Elder-closed-quota-six-full-primary-audit-20261130-r3.service','-p','MainPID','-p','ControlGroup','-p','ActiveState','-p','InvocationID'],text=True);print(json.dumps(r))
'''
print(json.dumps(remote('elder-six-audits-recovery-inputs','11',s))[:9500])
