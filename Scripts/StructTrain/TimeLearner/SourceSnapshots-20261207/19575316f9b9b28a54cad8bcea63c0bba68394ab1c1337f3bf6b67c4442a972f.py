from tl_remote_api_20261130 import *
import shutil
old=T/'Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r3-controls';j='Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4';D=T/(j+'-controls');D.mkdir();w=(old/'worker.py').read_text('utf8');assert w.count('_allocated_output_bytes(out)<=')==1;w=w.replace('_allocated_output_bytes(out)<=','(0 if not out.exists()else _allocated_output_bytes(out))<=');ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');shutil.copyfile(old/'patterns.json',D/'patterns.json');q=json.loads((old/'request.json').read_bytes());q.update(job_id=j,unit='timelearner-'+j,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('11','/home/user/timelearner-refactor',j,D,memory=3*1024**3,wall=36000))
s=r'''from pathlib import Path
import json
N=Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks/stockgen-ns-classic-m40-20261130/train/native');r={}
for index in [1,120,250,350]:
 p=N/('train_stopped_trial_'+str(index)+'.json');v=json.loads(p.read_bytes());r[p.name]=dict(keys=list(v),metadata={k:x for k,x in v.items()if k not in ('samples','sha256','frames','channels')},first_sample=(v.get('samples')or[None])[0])
e=json.loads((N/'execution.json').read_bytes());r['other_artifacts']=[v['path']for v in e['artifacts']if not v['path'].startswith('train_stopped_trial_')][:30];print(json.dumps(r))
'''
r=remote('Worker4-training-primary-trial-schema','4',s);print(json.dumps(r)[:7000])
