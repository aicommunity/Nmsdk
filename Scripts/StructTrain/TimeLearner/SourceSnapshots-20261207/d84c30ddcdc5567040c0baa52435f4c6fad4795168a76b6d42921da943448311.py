from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
p=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Cold-mode-matrix-Rs-quota-fr1392/request.json');q=json.loads(p.read_bytes());print(json.dumps(dict(request=str(p),kind=q['kind'],metadata=q['metadata'],output=q['output'],case_names=[r['name']for r in q['cases']],case_directories=[x.name for x in p.parent.iterdir()if x.is_dir()])))
'''
print(json.dumps(remote('elder-recorded-matrix-path','11',s))[:2500])
D=T/'Elder-closed-quota-six-full-primary-audit-20261130-controls';N=T/'Elder-closed-quota-six-full-primary-audit-20261130-r2-controls';N.mkdir();(N/'worker.py').write_bytes((D/'worker.py').read_bytes());q=json.loads((D/'request.json').read_bytes());q.update(job_id='Elder-closed-quota-six-full-primary-audit-20261130-r2',unit='timelearner-Elder-closed-quota-six-full-primary-audit-20261130-r2',matrix_request='/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Cold-mode-matrix-Rs-quota-fr1392/request.json');(N/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('11','/home/user/timelearner-refactor',q['job_id'],N,memory=10*1024**3,wall=14400))
