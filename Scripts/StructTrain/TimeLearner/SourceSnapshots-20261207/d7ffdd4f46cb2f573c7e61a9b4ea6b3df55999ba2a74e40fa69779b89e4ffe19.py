from pathlib import Path
import os,sys,json,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch,remote
diagnostic=json.loads((T/'tl-Worker4-balanced-launch-diagnostic-20261202.json').read_bytes())
assert diagnostic['output_parent_exists']is False and diagnostic['metadata_exists']is False and 'parallel_outputs_root_alias'in diagnostic['journal']
prepared=remote('Worker4-owned-cadence-output-parent-20261202','4','''from pathlib import Path
import json,shutil
P=Path('/home/user/TimeLearnerCadenceOutputs');assert P.parent.resolve(strict=True)==Path('/home/user') and not P.exists();P.mkdir()
assert P.resolve(strict=True)==P and not any(p.is_symlink()for p in (P,*P.parents))
print(json.dumps(dict(path=str(P),created=True,device=P.stat().st_dev,free_bytes=shutil.disk_usage(P).free,new_Native_calls=0)))
''')
old=json.loads((T/'tl-Worker4-Ns-balanced-short16-dispatch-20261202.json').read_bytes());q=old['request']
source=T/(q['job_id']+'-controls');job=q['job_id']+'-r2';D=T/(job+'-controls');assert not D.exists();D.mkdir();shutil.copyfile(source/'worker.py',D/'worker.py')
q.update(job_id=job,unit='timelearner-'+job)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('4',q['base'],job,D,memory=q['controller_memory_bytes'],wall=110000)
result=dict(request=q,launch=launch,output_parent_preparation=prepared,original_refusal=old,original_refusal_diagnostic=diagnostic)
(T/'tl-Worker4-Ns-balanced-short16-dispatch-20261202-r2.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=launch,expected_conditions=16,expected_observations=128,new_Train=False,output_parent_prepared=True)))
