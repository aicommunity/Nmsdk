from pathlib import Path
import os,sys,json,ast,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
def one(ip,sourcejob,job,predecessor):
 sq=json.loads((T/(sourcejob+'-controls')/'request.json').read_bytes())
 s=r'''from pathlib import Path
import sys,json,subprocess
sys.dont_write_bytecode=True;sys.path.insert(0,CONFIG['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
S=Path(CONFIG['primary_output']);closed=inspect(S/'train/process/contained');assert closed['all_processes_closed']
state=subprocess.check_output(['systemctl','--user','show',CONFIG['unit'],'-p','MainPID','-p','ActiveState'],text=True);assert 'MainPID=0\n'in state
process=json.loads((S/'train/process/result.json').read_bytes());ex=json.loads((S/'train/native/execution.json').read_bytes());assert process['execution']=='completed'and process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
print(json.dumps(dict(binding=dict(source=str(S),process=file_record(S/'train/process/result.json'),execution=file_record(S/'train/native/execution.json'),job=file_record(S/'train-job.json'),source_group=closed,snapshot_records=[file_record(p)for p in sorted((S/'train/native').glob('train_physical_model_data*.json'))]),training_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'],model_revision=ex['model_revision'],source_closed_unit=state)))
'''
 proof=remote(sourcejob+'-fresh-closure-for-audit',ip,'CONFIG='+repr(sq)+'\n'+s)
 (T/(sourcejob+'-fresh-closure-for-audit.json')).write_text(json.dumps(proof,indent=2)+'\n','utf8')
 s=r'''from pathlib import Path
import json,subprocess
O=Path('/home/user/timelearner-refactor/readbacks')/JOB;t=json.loads((O/'terminal.json').read_bytes());assert t['full_native_Train_audit_passed'];s=subprocess.check_output(['systemctl','--user','show','tl-'+JOB,'-p','MainPID','-p','ActiveState'],text=True);assert 'MainPID=0\n'in s
print(json.dumps(dict(terminal=t,unit=s)))
'''.replace('JOB',repr(predecessor))
 remote(job+'-predecessor-closed','11',s)
 old=T/'Elder-inhibition-ClassicNs-SegEI-retained-full-audit-20261203-r1-controls';q=json.loads((old/'request.json').read_bytes());D=T/(job+'-controls');D.mkdir();w=(old/'worker.py').read_bytes();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w)
 q.update(job_id=job,unit='tl-'+job,source=proof['binding']['source'],source_binding=proof['binding'],source_training_outcome=proof['training_outcome'],source_completed_boundary=proof['completed_boundary'],worker_sha256=hashlib.sha256(w).hexdigest())
 (D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('11',q['base'],job,D,memory=6*1024**3,wall=7500)
 (T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(dict(dispatch=r,source_outcome=proof['training_outcome'])),flush=True)
if __name__=='__main__':
 one('12','Jump12-inhibition-Classic-Rs-Gen-off-20261203-r1','Elder-inhibition-ClassicRs-Off-retained-full-audit-20261203-r1','Elder-inhibition-ClassicNs-Off-retained-full-audit-20261203-r1')
