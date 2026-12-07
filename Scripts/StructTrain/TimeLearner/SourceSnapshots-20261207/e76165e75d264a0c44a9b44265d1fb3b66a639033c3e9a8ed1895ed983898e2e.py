from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,datetime
B=Path('/home/user/Nmsdk-experiments/readbacks/branch-rs-balanced-short16-parallel4-jump12-20261201');rows={}
for case in ['reset-0','reset-1']:
 P=B/case;files={}
 for name in ['terminal.json','controller/result.json','controller/observer-error.json','run/run-manifest.json','run/process/result.json','run/process/observer-error.json','run/native/execution.json','run/native/evaluation.json']:
  p=P/name
  if p.is_file():
   v=json.loads(p.read_bytes());files[name]={k:x for k,x in v.items()if k in ['execution','validity','reason','returncode','all_processes_closed','runtime_provenance','model_revision','schema_version','kind','counts','observations','frozen_model_verified','error']};files[name]['trials']=len(v.get('trials',[]))
 rows[case]=dict(files=files,native_files=[dict(name=p.name,size=p.stat().st_size)for p in(P/'run/native').glob('*')if p.is_file()])
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),cases=rows)))
'''
print(json.dumps(remote('Jump12-cohort-closed-artifacts-20261201','12',s,timeout=60),ensure_ascii=False))
