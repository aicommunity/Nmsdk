from pathlib import Path
import os,sys,json,ast,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
D=T/'Jump12-observer-sdk-pair-20261202-controls';assert not(D/'.git').exists()
raw=(T/'tl-observer-sdk-pair-worker-20261202.py').read_bytes();ast.parse(raw,feature_version=(3,10));(D/'worker.py').write_bytes(raw)
q=json.loads((D/'request.json').read_bytes());q['worker_sha256']=hashlib.sha256(raw).hexdigest();q['controller_CPU_quota_percent']=200
q['assets']={f.name:hashlib.sha256(f.read_bytes()).hexdigest()for f in D.iterdir()if f.is_file()and f.name not in['worker.py','request.json']}
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
answer=control_dispatch('12',q['base'],q['job_id'],D,memory=q['controller_memory_bytes'],wall=260000,transport_timeout=240,cpu_quota_percent=200)
print(json.dumps(answer,ensure_ascii=False))
