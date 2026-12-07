from pathlib import Path
import os,sys,json,ast,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote,control_dispatch
s=r'''from pathlib import Path
import sys,json,subprocess
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
j='M40-inhibition-Branch-Ns-Gen-off-20261203-r1'
S=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203')/j
closed=inspect(S/'train/process/contained');assert closed['all_processes_closed']
state=subprocess.check_output(['systemctl','--user','show','tl-'+j,'-p','MainPID','-p','ActiveState'],text=True);assert 'MainPID=0\n'in state
process=json.loads((S/'train/process/result.json').read_bytes());ex=json.loads((S/'train/native/execution.json').read_bytes())
assert process['execution']=='completed'and process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
term=Path('/media/user/Data/TimeLearnerRefactor/readbacks')/j/'terminal.json';t=json.loads(term.read_bytes());assert t['execution']=='completed'and t['all_Native_groups_closed']
print(json.dumps(dict(binding=dict(source=str(S),process=file_record(S/'train/process/result.json'),execution=file_record(S/'train/native/execution.json'),job=file_record(S/'train-job.json'),source_group=closed,snapshot_records=[file_record(p)for p in sorted((S/'train/native').glob('train_physical_model_data*.json'))]),training_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'],model_revision=ex['model_revision'],source_closed_unit=state,terminal=file_record(term))))
'''
proof=remote('M40-BranchNs-Off-source-closed','17',s)
(T/'tl-M40-BranchNs-Off-source-closed-20261203.json').write_text(json.dumps(proof,indent=2)+'\n','utf8')
old=T/'M40-inhibition-Branch-Ns-Gen-off-20261203-r1-controls'
q=json.loads((old/'request.json').read_bytes());job='M40-inhibition-Branch-Rs-Gen-off-20261203-r1'
D=T/(job+'-controls');D.mkdir();w=(old/'worker.py').read_bytes();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w)
q.update(job_id=job,unit='tl-'+job,case_ids=['Branch-Rs-Gen-off'],metadata_output=q['registry_root']+'/readbacks/'+job,primary_output='/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203/'+job,worker_sha256=hashlib.sha256(w).hexdigest(),prior_case_closed='M40-inhibition-Branch-Ns-Gen-off-20261203-r1: original Native and controller closed',purpose='Last previously declared case of the finite20 inhibition block; unchanged physics, targets, tolerances and budgets.',new_cold_Train=True,not_a_repeat_Train=True)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
r=control_dispatch('17',q['control_root'],job,D,memory=4*1024**3,wall=43800)
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(dict(dispatch=r,previous_outcome=proof['training_outcome'])))
