from pathlib import Path
import os,sys,json,ast,hashlib,base64,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
job='Jump12-inhibition-ClassicRs-Both-retained-recognition-20261203-r1';D=T/(job+'-controls');D.mkdir()
old=json.loads((T/'Elder-inhibition-ClassicRs-retained-Train-full-audit-20261203-r1-controls/request.json').read_bytes())
source=old['source']
s=r'''from pathlib import Path
import sys,json
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
S=Path(SOURCE);closed=inspect(S/'train/process/contained');assert closed['all_processes_closed']
process=json.loads((S/'train/process/result.json').read_bytes());ex=json.loads((S/'train/native/execution.json').read_bytes())
assert process['execution']=='completed' and process['runtime_provenance']=='loaded_files_captured' and process['all_processes_closed']
assert ex['training_outcome']=='invalid_observation' and not ex['completed_boundary']
print(json.dumps(dict(source=str(S),process=file_record(S/'train/process/result.json'),execution=file_record(S/'train/native/execution.json'),job=file_record(S/'train-job.json'),source_group=closed,snapshot_records=[file_record(p)for p in sorted((S/'train/native').glob('train_physical_model_data*.json'))])))
'''.replace('SOURCE',repr(source))
binding=remote('Jump12-ClassicRs-Both-source-binding','17',s)
auditjob='Elder-inhibition-ClassicRs-retained-Train-full-audit-20261203-r1'
s=r'''from pathlib import Path
import json,base64,hashlib
O=Path('/home/user/timelearner-refactor/readbacks')/JOB;r={}
for name in ['full-primary-audit.json','terminal.json']:
 p=O/name;raw=p.read_bytes();r[name]=dict(record=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),base64=base64.b64encode(raw).decode())
term=json.loads((O/'terminal.json').read_bytes());assert term['full_native_Train_audit_passed'] and term['training_outcome']=='invalid_observation'
print(json.dumps(r))
'''.replace('JOB',repr(auditjob))
carrier=remote('Jump12-ClassicRs-Both-full-audit-Git-carrier','11',s)
records={}
for name,row in carrier.items():
 raw=base64.b64decode(row['base64'],validate=True);rec=row['record'];assert len(raw)==rec['size'] and hashlib.sha256(raw).hexdigest()==rec['sha256'];(D/('auditor-'+name)).write_bytes(raw);records[name]=rec
prior=T/'m40-inhibition-classicns-both-recognition-20261203-r2-controls'
worker=(prior/'worker.py').read_text('utf8')
oldclose="inspect(S/'train/process/contained')['all_processes_closed']"
newclose="q['source_binding']['source_group']['all_processes_closed']"
assert worker.count(oldclose)==1;worker=worker.replace(oldclose,newclose)
worker=worker.replace('shutil.disk_usage(B).free>=8*1024**3','shutil.disk_usage(B).free>=32*1024**3')
worker=worker.replace('minimum_free_bytes=8*1024**3','minimum_free_bytes=32*1024**3')
needle="sourcejob=json.loads((S/'train-job.json').read_bytes());"
assert worker.count(needle)==1
worker=worker.replace(needle,"\n for source_key in ('process','execution','job'):req(file_record(Path(q['source_binding'][source_key]['path']))==q['source_binding'][source_key],'original_M40_source_binding_changed:'+source_key)\n "+needle)
worker=worker.replace('original_Native_group_closed=True,new_Train=False','original_Native_group_closed=True,original_group_reobserved_on_M40=True,original_group_not_reinspected_on_this_other_host=True,new_Train=False')
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_bytes(worker.encode());shutil.copyfile(prior/'patterns.json',D/'patterns.json')
q=json.loads((prior/'request.json').read_bytes());H='/home/user/Nmsdk-builds/Jump12-H1-native-SDK-20261203-r2'
q.update(job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/inhibition-launch-cd04b86193cd-20261203',actor_commit='cd04b86193cd559f45dd337c1e461ed2a0338573',sdk=H+'/source',runtime=H+'/logs/NeuroModelerConsole-runtime.json',source=source,source_binding=binding,source_DATA4=binding['snapshot_records'][0],auditor_original_records=records,case_id='Classic-Rs-Gen-both',worker_sha256=hashlib.sha256(worker.encode()).hexdigest(),minimum_free_bytes=32*1024**3,original_host='M40',new_Train=False,new_runtime_admission='jump12-h1-native12-reader4-20261203-r1: exact12 Native and4 actual reader passed; source closure8bf/216/33e9 unchanged')
q.pop('first_preparation_refusal_preserved',None)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
r=control_dispatch('12',q['base'],job,D,memory=1024**3,wall=30600)
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
