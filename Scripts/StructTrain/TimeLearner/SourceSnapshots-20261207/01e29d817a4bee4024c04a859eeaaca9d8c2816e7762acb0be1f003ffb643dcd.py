from pathlib import Path
import os,sys,json,ast,hashlib,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old=T/'Jump12-inhibition-ClassicRs-Both-retained-recognition-20261203-r1-controls'
job='Jump12-inhibition-ClassicRs-Both-retained-recognition-20261203-r2';D=T/(job+'-controls');D.mkdir()
w=(old/'worker.py').read_text('utf8');needle="native_edit(CC,cancel_file=C/'cancel.request')";assert w.count(needle)==1;w=w.replace(needle,'native_edit(CC)');ast.parse(w,feature_version=(3,10))
q=json.loads((old/'request.json').read_bytes());q.update(job_id=job,unit='tl-'+job,worker_sha256=hashlib.sha256(w.encode()).hexdigest(),preserved_preparation_refusal='r1: physical_export_cancel_requires_windows_backend before first Native; native12/reader4 acceptance and all full Train audits retained; Linux call uses actual run(controls) API. Owned unit and phase boundary guards retain cancellation authority.')
for n in ['patterns.json','auditor-full-primary-audit.json','auditor-terminal.json']:shutil.copyfile(old/n,D/n)
(D/'worker.py').write_bytes(w.encode());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
r=control_dispatch('12',q['base'],job,D,memory=1024**3,wall=30600)
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
