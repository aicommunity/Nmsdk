from pathlib import Path
import os,sys,json,hashlib,ast,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
source='/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203/M40-inhibition-Classic-Ns-Preinh2_5-both-20261203-r1'
s=r'''from pathlib import Path
import sys,json,subprocess
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
S=Path(SOURCE);closed=inspect(S/'train/process/contained');assert closed['all_processes_closed'];state=subprocess.check_output(['systemctl','--user','show','tl-M40-inhibition-Classic-Ns-Preinh2_5-both-20261203-r1','-p','MainPID','-p','ActiveState'],text=True);assert 'MainPID=0\n'in state
terminal=json.loads(Path('/media/user/Data/TimeLearnerRefactor/readbacks/M40-inhibition-Classic-Ns-Preinh2_5-both-20261203-r1/terminal.json').read_bytes());assert terminal['execution']=='completed'and terminal['all_Native_groups_closed'];process=json.loads((S/'train/process/result.json').read_bytes());ex=json.loads((S/'train/native/execution.json').read_bytes());assert process['execution']=='completed'and process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
binding=dict(source=str(S),process=file_record(S/'train/process/result.json'),execution=file_record(S/'train/native/execution.json'),job=file_record(S/'train-job.json'),source_group=closed,snapshot_records=[file_record(p)for p in sorted((S/'train/native').glob('train_physical_model_data*.json'))])
print(json.dumps(dict(binding=binding,training_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'],model_revision=ex['model_revision'],source_terminal=terminal,source_closed_unit=state)))
'''.replace('SOURCE',repr(source))
proof=remote('M40-ClassicNs-Preinh-source-closed','17',s);(T/'tl-M40-ClassicNs-Preinh-source-closed-20261203.json').write_text(json.dumps(proof,indent=2)+'\n','utf8')
def train():
 old=T/'M40-inhibition-Classic-Ns-Preinh2_5-both-20261203-r1-controls';q=json.loads((old/'request.json').read_bytes());job='M40-inhibition-Classic-Rs-Preinh2_5-both-20261203-r1';D=T/(job+'-controls');D.mkdir();w=(old/'worker.py').read_bytes();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w)
 q.update(job_id=job,unit='tl-'+job,case_ids=['Classic-Rs-Preinh2_5-both'],metadata_output=q['registry_root']+'/readbacks/'+job,primary_output='/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203/'+job,worker_sha256=hashlib.sha256(w).hexdigest(),prior_case_closed='M40-inhibition-Classic-Ns-Preinh2_5-both-20261203-r1: original source Native and controller closed',new_cold_Train=True,not_a_repeat_Train=True)
 (D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('17',q['control_root'],job,D,memory=4*1024**3,wall=43800);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');return dict(ip='17',Train=r)
def audit():
 old=T/'Elder-inhibition-ClassicNs-SegEI-retained-full-audit-20261203-r1-controls';q=json.loads((old/'request.json').read_bytes());job='Elder-inhibition-ClassicNs-Preinh-retained-full-audit-20261203-r1';D=T/(job+'-controls');D.mkdir();w=(old/'worker.py').read_bytes();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w)
 q.update(job_id=job,unit='tl-'+job,source=source,source_binding=proof['binding'],source_training_outcome=proof['training_outcome'],source_completed_boundary=proof['completed_boundary'],worker_sha256=hashlib.sha256(w).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('11',q['base'],job,D,memory=6*1024**3,wall=7800);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');return dict(ip='11',audit=r,source_outcome=proof['training_outcome'])
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for f in concurrent.futures.as_completed([ex.submit(train),ex.submit(audit)]):
  try:print(json.dumps(f.result()),flush=True)
  except Exception as e:print(json.dumps(dict(error=repr(e))),flush=True)
