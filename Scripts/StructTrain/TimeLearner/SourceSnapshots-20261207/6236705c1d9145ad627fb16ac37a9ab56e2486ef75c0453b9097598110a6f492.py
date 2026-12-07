from pathlib import Path
import os,sys,json,ast,hashlib,base64,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
def one(ip,case,auditjob,job,source_ip='17'):
 aq=json.loads((T/(auditjob+'-controls')/'request.json').read_bytes());source=aq['source']
 s=r'''from pathlib import Path
import sys,json,shutil
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
S=Path(SOURCE);closed=inspect(S/'train/process/contained');assert closed['all_processes_closed']
p=json.loads((S/'train/process/result.json').read_bytes());ex=json.loads((S/'train/native/execution.json').read_bytes());assert p['execution']=='completed'and p['all_processes_closed']and p['runtime_provenance']=='loaded_files_captured'and ex['training_outcome']in('invalid_observation','budget_exhausted')and not ex['completed_boundary']
meta=Path('/media/user/Data/TimeLearnerRefactor')/'readbacks'/S.name;assert meta.is_dir();failure=meta/'failure.json'
print(json.dumps(dict(binding=dict(source=str(S),process=file_record(S/'train/process/result.json'),execution=file_record(S/'train/native/execution.json'),job=file_record(S/'train-job.json'),source_group=closed,snapshot_records=[file_record(p)for p in sorted((S/'train/native').glob('train_physical_model_data*.json'))]),metadata_free_bytes=shutil.disk_usage('/media/user/Data/TimeLearnerRefactor').free,training_outcome=ex['training_outcome'],source_controller_failure=file_record(failure)if failure.is_file()else None)))
'''.replace('SOURCE',repr(source))
 if source_ip=='12':
  s=s.replace('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203','/home/user/Nmsdk-experiments/operators/inhibition-launch-cd04b86193cd-20261203').replace('/media/user/Data/TimeLearnerRefactor','/home/user/Nmsdk-experiments')
 proof=remote(job+'-source-closed',source_ip,s)
 s=r'''from pathlib import Path
import json,base64,hashlib,subprocess
O=Path('/home/user/timelearner-refactor/readbacks')/JOB;r={}
state=subprocess.check_output(['systemctl','--user','show','tl-'+JOB,'-p','MainPID','-p','ActiveState'],text=True);assert 'MainPID=0\n'in state
term=json.loads((O/'terminal.json').read_bytes());assert term['full_native_Train_audit_passed']and term['training_outcome']==SOURCE_OUTCOME
for name in('full-primary-audit.json','terminal.json'):
 p=O/name;raw=p.read_bytes();r[name]=dict(record=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),base64=base64.b64encode(raw).decode())
print(json.dumps(r))
'''.replace('JOB',repr(auditjob)).replace('SOURCE_OUTCOME',repr(proof['training_outcome']))
 carrier=remote(job+'-audit-carrier','11',s);D=T/(job+'-controls');D.mkdir();records={}
 for name,row in carrier.items():
  raw=base64.b64decode(row['base64'],validate=True);rec=row['record'];assert len(raw)==rec['size']and hashlib.sha256(raw).hexdigest()==rec['sha256'];(D/('auditor-'+name)).write_bytes(raw);records[name]=rec
 old=T/('Jump12-inhibition-ClassicRs-NextSeg-retained-recognition-20261203-r1-controls'if ip=='12'else'm40-inhibition-classicns-both-recognition-20261203-r3-controls')
 q=json.loads((old/'request.json').read_bytes());w=(old/'worker.py').read_text('utf8');q['maximum_output_bytes']=512*1024**2
 assert w.count("ex['training_outcome']=='invalid_observation'")==1
 w=w.replace("ex['training_outcome']=='invalid_observation'","ex['training_outcome']==q['source_training_outcome']")
 if ip=='17':
  assert proof['metadata_free_bytes']>=8*1024**3+512*1024**2
  w=w.replace('source_controller_JSON_failure_retained=True',"source_controller_JSON_failure_retained=q['source_controller_JSON_failure_retained']")
  needle=" sourcejob=json.loads((S/'train-job.json').read_bytes());"
  assert w.count(needle)==1
  w=w.replace(needle," for source_key in ('process','execution','job'):req(file_record(Path(q['source_binding'][source_key]['path']))==q['source_binding'][source_key],'original_source_binding_changed:'+source_key)\n"+needle)
  q['output_admission_basis']='New attempts after verified cache offload reserve512MiB for the whole finite chain, including prior phases and serialized128MiB Native edits. Floor8GiB retained. Existing attempts and their refusal remain unchanged; no completed probe is repeated.'
 q.update(job_id=job,unit='tl-'+job,source=source,source_binding=proof['binding'],source_DATA4=proof['binding']['snapshot_records'][0],auditor_original_records=records,case_id=case,worker_sha256=hashlib.sha256(w.encode()).hexdigest(),source_training_outcome=proof['training_outcome'],source_controller_JSON_failure_retained=proof['source_controller_failure']is not None,source_controller_failure=proof['source_controller_failure'],purpose='Actual baseline/calibration-confirmation-if-candidate/frozen-Test of another fully audited stopped model; no Train repetition.')
 for k in('first_preparation_refusal_preserved','second_preparation_refusal_preserved','preserved_preparation_refusal','previous_retained_recognition_closed'):q.pop(k,None)
 ast.parse(w,feature_version=(3,10));assert 'native_edit(CC,cancel_file='not in w
 (D/'worker.py').write_bytes(w.encode());shutil.copyfile(old/'patterns.json',D/'patterns.json');(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
 r=control_dispatch(ip,q['base'],job,D,memory=1024**3,wall=30600)
 (T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(dict(worker=ip,case=case,dispatch=r)),flush=True)
if __name__=='__main__':
 one('12','Classic-Rs-Preinh2_5-both','Elder-inhibition-ClassicRs-Preinh-retained-full-audit-20261203-r1','Jump12-inhibition-ClassicRs-Preinh-retained-recognition-20261203-r1')
 one('17','Branch-Ns-Gen-off','Elder-inhibition-BranchNs-Off-retained-full-audit-20261203-r1','M40-inhibition-BranchNs-Off-retained-recognition-20261203-r1')
