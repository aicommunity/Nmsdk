from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
source=json.loads((T/'tl-M40-Rs-long16-gallery-dispatch-20261202.json').read_bytes())
old=T/'M40-ClassicNs32-SomaLT-report-cache-20261202-controls';q=json.loads((old/'request.json').read_bytes())
job='M40-ClassicRs-long16-SomaLT-report-cache-20261202';D=T/(job+'-controls');assert not D.exists();D.mkdir()
state=dict(line.split('=',1)for line in source['launch']['state'].splitlines())
q.update(job_id=job,unit='timelearner-'+job,source_job=source['request']['job_id'],source_invocation_id=state['InvocationID'],
 source_cache=source['request']['output_root']+'/'+source['request']['job_id'],
 destination='/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/ClassicRs-long16-SomaLT-20261202',expected_observations=128)
text=(old/'worker.py').read_text('utf8');needle="terminal['observations']==256"
assert text.count(needle)==1
text=text.replace(needle,"terminal['observations']==q['expected_observations']",1)
ast.parse(text,feature_version=(3,10));(D/'worker.py').write_text(text,'utf8')
q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest()
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('17',q['base'],job,D,memory=q['memory_bytes'],wall=27000)
(T/'tl-M40-Rs16-gallery-publication-dispatch-20261202.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=launch,new_Native_calls=0,expected_observations=128)))
