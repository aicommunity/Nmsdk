from tl_remote_api_20261130 import *
old=T/'ClassicRs-baseline-fourth-reset-independent-reader4-20261130-controls';q=json.loads((old/'request.json').read_bytes());j='ClassicRs-candidate-fourth-reset-independent-reader4-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();w=(old/'worker.py').read_text('utf8');ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q.update(job_id=j,unit='timelearner-'+j,catalogues={role:dict(relative='experiments/2026-11-30/'+name+'.json',sha256=sha)for role,name,sha in [('primary','ClassicRs-candidate-fourth-reset-full-primary-20261130','d3bda7e0e7f9a23525150f76f387d3dcd84bb60830a5c5fe98d7dd1b34ac3d4d'),('figures','ClassicRs-candidate-fourth-reset-Soma-LT-report-20261130','4d42a9819d5f21c912ad3ae8c7456af0c6740c2c663fc4a9a2f996f0aba93053')]},worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('4',q['base'],j,D,memory=7*1024**3,wall=19000))
s=r'''from pathlib import Path
import json
D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Cold-mode-matrix-Rs-quota-fr1392');rows=[]
for d in D.iterdir():
 if d.is_dir()and(d/'native/job.json').is_file():
  p=d/'native/job.json';j=json.loads(p.read_bytes());rows.append(dict(name=d.name,branch=j['configuration']['model']['branch'],normalization=j['configuration']['model']['normalization'],initial_present=(d/'native/initial-state.json').is_file()))
print(json.dumps(rows))
'''
print(remote('Branch-Rs-COn-source-cases12','12',s))
