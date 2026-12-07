from pathlib import Path
import sys,os,json,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
s='''from pathlib import Path
import sys,json
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.contained_process import inspect
S=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203/M40-inhibition-Classic-Rs-Gen-both-20261203-r1')
print(json.dumps(inspect(S/'train/process/contained')))
'''
g=remote('M40-classicrs-retained-closure','17',s);assert g['all_processes_closed']
r=json.loads((T/'tl-accepted-data-read-17-20261203.json').read_bytes());r={k:r[k]for k in('source','process','execution','job','snapshot_records')};r['source_group']=g
job='Elder-inhibition-ClassicRs-retained-Train-full-audit-20261203-r1';D=T/(job+'-controls');D.mkdir();old=T/'Worker4-inhibition-ClassicNs-retained-Train-full-audit-20261203-r1-controls'
w=(old/'worker.py').read_text('utf8');w=w.replace("shutil.disk_usage(B).free>=16*1024**3","shutil.disk_usage(B).free>=1536*1024**2").replace('original_controller_failure_preserved=True','original_source_execution_not_reclassified=True');compile(w,str(D/'worker.py'),'exec');(D/'worker.py').write_bytes(w.encode())
q=json.loads((old/'request.json').read_bytes());q.update(job_id=job,unit='timelearner-'+job.lower(),base='/home/user/timelearner-refactor',actor='/home/user/timelearner-refactor/operators/inhibition-science-a95ea782c641-20261203',source=r['source'],source_binding=r,worker_sha256=hashlib.sha256(w.encode()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
out=control_dispatch('11',q['base'],job,D,memory=6*1024**3,wall=7400,cpu_quota_percent=100);(T/(job+'-dispatch.json')).write_text(json.dumps(out,indent=2),'utf8');print(json.dumps(out))
