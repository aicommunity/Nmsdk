from pathlib import Path
import sys,os,json,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
s='''from pathlib import Path
import sys,json,shutil
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/m40-inhibition-classicns-both-recognition-20261203-r3';t=json.loads((O/'terminal.json').read_bytes());p=Reservations.read_snapshot(B/'resource-reservations.sqlite3');assert t['execution']=='completed'and t['all_owned_Native_groups_closed']and p['reserved']['slots']==0;assert all(inspect(x.parent)['all_processes_closed']for x in O.rglob('owned-unit.json'));print(json.dumps(dict(Main_slots_free=p['available']['slots'],metadata_free=shutil.disk_usage(B).free,data2_free=shutil.disk_usage('/mnt/disk2tb/Nmsdk-StructTrainExpData').free)))
'''
pre=remote('M40-new-case-seven-admission','17',s);assert pre['metadata_free']>=8*1024**3+4*1024**2 and pre['data2_free']>=38*1024**3
old=T/'M40-inhibition-Classic-Ns-Gen-nextseg-20261203-r1-controls';job='M40-inhibition-Classic-Rs-Gen-nextseg-20261203-r1';D=T/(job+'-controls');D.mkdir();shutil.copyfile(old/'worker.py',D/'worker.py');q=json.loads((old/'request.json').read_bytes());q.update(job_id=job,unit='tl-'+job,metadata_output=q['registry_root']+'/readbacks/'+job,primary_output='/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203/'+job,case_ids=['Classic-Rs-Gen-next_segment'],previous_cases_not_repeated=['Classic-Ns-Gen-both','Classic-Rs-Gen-both','Classic-Ns-Gen-next_segment'],prior_scientific_state='Classic Ns Both native baseline8/Test8 completed NonSeparable; no source Train repeated');(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('17',q['control_root'],job,D,memory=12*1024**3,wall=44000,cpu_quota_percent=100);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(dict(dispatch=r,preflight=pre)))
