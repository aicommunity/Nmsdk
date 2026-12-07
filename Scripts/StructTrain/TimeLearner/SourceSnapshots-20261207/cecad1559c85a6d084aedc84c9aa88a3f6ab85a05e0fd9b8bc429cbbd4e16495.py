from pathlib import Path
import os,sys,json,shutil,hashlib,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(R),str(T)]
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from tl_remote_api_20261130 import control_dispatch
old=T/'M40-ClassicRs-balanced-short16-split-Data2-archive-20261202-controls'
job='M40-ClassicRs-balanced-short16-split-Data2-archive-20261202-r2';D=T/(job+'-controls')
assert not D.exists();shutil.copytree(old,D,ignore=shutil.ignore_patterns('.git','source.pack'))
q=json.loads((D/'request.json').read_bytes());q.update(job_id=job,unit='timelearner-'+job,actor=q['base']+'/operators/split-output-archive-'+q['actor_commit'][:12]+'-20261202-r2')
oldp=json.loads((old/'projection.json').read_bytes())
projection=build_projection(R,q['actor_commit'],oldp['prefixes'],D/'source.pack');projection['pack']['path']='source.pack'
(D/'projection.json').write_text(json.dumps(projection,indent=2)+'\n','utf8')
receiver=T/'M40-split-short16-r2-offline-receiver-20261202';assert not receiver.exists()
receipt=restore_repository(receiver,projection,D)
plan=dict(original_attempt='M40-ClassicRs-balanced-short16-split-Data2-archive-20261202',original_failed_before_archive=True,new_Native_calls=0,
    failure='Offline checkout lacked Git policy blob f5dd4749f067e60edfc5b27b67f1f19a9c703477; previous failure preserved.',
    repaired_packet='Rebuilt same exact actor commit with all Git policy blobs; network-free checkout verified.',offline_restore=receipt)
(D/'retry-source-proof.json').write_text(json.dumps(plan,indent=2)+'\n','utf8')
q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest()
ast.parse((D/'worker.py').read_text('utf8'),feature_version=(3,10))
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('17',q['base'],job,D,memory=q['memory_bytes'],wall=173100,transport_timeout=160,cpu_quota_percent=100)
value=dict(request=q,launch=launch,offline_restore=receipt)
(T/'tl-M40-split-short16-archive-dispatch-20261202-r2.json').write_text(json.dumps(value,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=launch,source_actor_unchanged=q['actor_commit'],new_Native_calls=0)))
