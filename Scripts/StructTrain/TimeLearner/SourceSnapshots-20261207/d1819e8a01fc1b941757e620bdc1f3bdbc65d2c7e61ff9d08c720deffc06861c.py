from pathlib import Path
import os,sys,json,ast,hashlib,base64,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
job='Jump12-inhibition-ClassicRs-NextSeg-retained-recognition-20261203-r1';D=T/(job+'-controls');D.mkdir()
sourceq=json.loads((T/'Elder-inhibition-ClassicRs-NextSeg-retained-full-audit-20261203-r1-controls/request.json').read_bytes());source=sourceq['source']
s=r'''from pathlib import Path
import sys,json
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
S=Path(SOURCE);closed=inspect(S/'train/process/contained');assert closed['all_processes_closed']
process=json.loads((S/'train/process/result.json').read_bytes());ex=json.loads((S/'train/native/execution.json').read_bytes());assert process['execution']=='completed' and process['runtime_provenance']=='loaded_files_captured' and process['all_processes_closed'];assert ex['training_outcome']=='invalid_observation'and not ex['completed_boundary']
print(json.dumps(dict(source=str(S),process=file_record(S/'train/process/result.json'),execution=file_record(S/'train/native/execution.json'),job=file_record(S/'train-job.json'),source_group=closed,snapshot_records=[file_record(p)for p in sorted((S/'train/native').glob('train_physical_model_data*.json'))])))
'''.replace('SOURCE',repr(source))
binding=remote('Jump12-ClassicRs-NextSeg-source-binding','17',s)
s=r'''from pathlib import Path
import json,base64,hashlib
O=Path('/home/user/timelearner-refactor/readbacks/Elder-inhibition-ClassicRs-NextSeg-retained-full-audit-20261203-r1');r={}
for name in ['full-primary-audit.json','terminal.json']:
 p=O/name;raw=p.read_bytes();r[name]=dict(record=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),base64=base64.b64encode(raw).decode())
term=json.loads((O/'terminal.json').read_bytes());assert term['full_native_Train_audit_passed']and term['training_outcome']=='invalid_observation';print(json.dumps(r))
'''
carrier=remote('Jump12-ClassicRs-NextSeg-full-audit-Git-carrier','11',s);records={}
for name,row in carrier.items():
 raw=base64.b64decode(row['base64'],validate=True);rec=row['record'];assert len(raw)==rec['size']and hashlib.sha256(raw).hexdigest()==rec['sha256'];(D/('auditor-'+name)).write_bytes(raw);records[name]=rec
old=T/'Jump12-inhibition-ClassicRs-Both-retained-recognition-20261203-r2-controls';w=(old/'worker.py').read_text('utf8');needle='source_controller_JSON_failure_retained=True';assert w.count(needle)==2;w=w.replace(needle,"source_controller_JSON_failure_retained=q['source_controller_JSON_failure_retained']");assert 'native_edit(CC,cancel_file='not in w;ast.parse(w,feature_version=(3,10))
q=json.loads((old/'request.json').read_bytes());q.update(job_id=job,unit='tl-'+job,source=source,source_binding=binding,source_DATA4=binding['snapshot_records'][0],auditor_original_records=records,case_id='Classic-Rs-Gen-next_segment',worker_sha256=hashlib.sha256(w.encode()).hexdigest(),source_controller_JSON_failure_retained=False,purpose='Evaluate a different already completed and fully audited stopped model; no Train repetition')
q.pop('preserved_preparation_refusal',None);q['previous_retained_recognition_closed']='Jump12-inhibition-ClassicRs-Both-retained-recognition-20261203-r2: actual baseline8 and Test8 completed; unit MainPID=0'
shutil.copyfile(old/'patterns.json',D/'patterns.json');(D/'worker.py').write_bytes(w.encode());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
r=control_dispatch('12',q['base'],job,D,memory=1024**3,wall=30600);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
