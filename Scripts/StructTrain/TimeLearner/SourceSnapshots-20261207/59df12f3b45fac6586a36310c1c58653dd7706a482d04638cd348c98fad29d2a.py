from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old=json.loads((T/'tl-Elder-geometry8-full-audit-r2-dispatch-20261202.json').read_bytes())['request'];job='Elder-ClassicNs-geometry8-full-audit-DATA-20261202-r3';D=T/(job+'-controls');D.mkdir()
worker=(T/'Elder-ClassicNs-geometry8-full-audit-DATA-20261202-controls/worker.py').read_text('utf8');ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q={**old,'job_id':job,'unit':'timelearner-'+job,'maximum_local_output_bytes':1024**2,'worker_sha256':hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),'previous_preparation_failed_before_audit':old['job_id'],'reuses_verified_production_actor_without_new_checkout':True,'local_budget_basis':'Small audit/receipt metadata only; model DATA and publication stay on disk2tb; the previous real299 full audit was 65016 bytes; full403 source audit remains unchanged.'}
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
v=dict(request=q,launch=control_dispatch('11',q['base'],job,D,memory=q['memory_bytes'],wall=11000))
(T/'tl-Elder-geometry8-full-audit-r3-dispatch-20261202.json').write_text(json.dumps(v,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=v['launch'],local_metadata_MiB=1,full403_audit_unchanged=True,DATA2_output_MiB=256,new_Train=False)))
