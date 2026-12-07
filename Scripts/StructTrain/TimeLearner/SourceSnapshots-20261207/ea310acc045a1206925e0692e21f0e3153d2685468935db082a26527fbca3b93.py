from tl_remote_api_20261130 import *
import shutil
old=T/'Matched-Ns-six-rejected-candidates-analysis4-20261130-controls';j='Matched-Ns-six-rejected-candidates-analysis4-20261130-r2';D=T/(j+'-controls');D.mkdir();w=(old/'worker.py').read_text('utf8').replace("and ledger['independent_delivery_completeness_verified']and ledger['producer_log_intact']","and ledger['producer_log_intact']").replace('recovery_ledger_integrity_verified=True,','recovery_ledger_digest_and_producer_log_verified=True,independent_delivery_completeness_verified=ledger[\'independent_delivery_completeness_verified\'],');ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=json.loads((old/'request.json').read_bytes());q.update(job_id=j,unit='timelearner-'+j,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('4','/home/user/Nmsdk-experiments',j,D,memory=4*1024**3,wall=3600))
for p in T.glob('*20261130-controls/request.json'):
 try:
  v=json.loads(p.read_bytes())
  if 'patterns'in v:print(p.parent.name, list(v['patterns'][0]))
 except (ValueError,IndexError,KeyError):pass
