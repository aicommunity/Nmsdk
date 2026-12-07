from pathlib import Path
import os,sys,json,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
q=json.loads((T/'tl-ClassicRs-short16-reader-gallery-prepared-20261203.json').read_bytes())
q['source_root_commit']=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
D=T/(q['job_id']+'-controls');(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
r=control_dispatch('17',q['base'],q['job_id'],D,memory=q['memory_bytes'],wall=q['maximum_wall_seconds'],cpu_quota_percent=200,transport_timeout=55)
(T/'tl-ClassicRs-short16-reader-gallery-20261203-dispatch.json').write_text(json.dumps(dict(request=q,launch=r),indent=2)+'\n','utf8')
print(json.dumps(r))
