from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
source=json.loads((T/'tl-M40-long16-archive-source-preflight-20261202.json').read_bytes())
assert source['supports_version5']and source['main_reserved']==dict(slots=0,memory_bytes=0,disk_bytes=0)
previous=json.loads((T/'tl-M40-split-short16-archive-dispatch-20261202-r2.json').read_bytes())
job='M40-ClassicRs-balanced-long16-primary-Data2-20261202';D=T/(job+'-controls');assert not D.exists();D.mkdir()
q=previous['request'];B=q['base'];q.update(job_id=job,unit='timelearner-'+job,
    source=source['source'],source_terminal=source['source_terminal'],source_unit=source['source_unit'],
    source_invocation_id='2406dce3dd3f4af1a72b6e6994ec9f8f',source_directories=source['source_directories'],
    expected_case_ids=source['expected_case_ids'],model_revision=source['model_revision'],threshold=source['threshold'],
    auxiliary_records=[source['runtime'],source['source_manifest']],
    control_repositories=[dict(path=str(Path(source['source_request']['path']).parent),commit=source['control_commit'])])
q['split_output']=dict(kind='closed_parallel_orders_split_output_v1',request=source['source_request'],
    terminal=source['source_terminal'],owner=source['source_owner'],unit=source['source_unit'],invocation_id=q['source_invocation_id'])
for key in ('bootstrap_actor','contract_acceptance_sha256'):q.pop(key,None)
worker="""from pathlib import Path
import json,sys
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.linux_closed_cadence_data2_archive import run
run(C/'request.json')
"""
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest()
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
(D/'source-preflight.json').write_text(json.dumps(source,indent=2)+'\n','utf8')
launch=control_dispatch('17',B,job,D,memory=q['memory_bytes'],wall=21600,transport_timeout=55,cpu_quota_percent=100)
value=dict(request=q,launch=launch)
(T/'tl-M40-long16-primary-archive-dispatch-20261202.json').write_text(json.dumps(value,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=launch,new_Native_calls=0)))
