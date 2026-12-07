from pathlib import Path
import datetime,hashlib,importlib.util,json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-candidate-cap-tools-win-dp6'));sys.dont_write_bytecode=True
p=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert hashlib.sha256(p.read_bytes()).hexdigest()=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();c=b/'controls/Classic-cap24-after-cap8-audit-dx29';job=b/'jobs/classic-n0-length4-cap24-dp17';r=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),control_files={},job_exists=job.exists(),owners=[],job_files={})
for n in ['owner.json','cap24-starting.json','terminal.json','exception.json']:
 p=c/n
 if p.is_file():r['control_files'][n]=json.loads(p.read_bytes())
if(c/'owner.json').is_file():r['supervisor_live']=live(api,k,json.loads((c/'owner.json').read_bytes()))
for p in job.rglob('owned-process.json'):
 o=json.loads(p.read_bytes());r['owners'].append(dict(directory=str(p.relative_to(job)),owner=o,live=live(api,k,o)))
for n in ['preflight-accepted.json','cold-start-comparison.json','terminal.json','exception.json','full-primary-audit.json','full-audit-result.json']:
 p=job/n
 if p.is_file():r['job_files'][n]=json.loads(p.read_bytes())
r['audit_owner_files']=[]
for p in c.rglob('owned-process.json'):
 o=json.loads(p.read_bytes());r['audit_owner_files'].append(dict(path=str(p.relative_to(c)),owner=o,live=live(api,k,o)))
p=job/'train/native/execution.json'
if p.is_file():
 v=json.loads(p.read_bytes());r['Native_execution']={key:value for key,value in v.items()if key!='artifacts'};r['Native_execution']['artifact_count']=len(v['artifacts'])
f=c/'original-case/full-primary-audit.json'
if f.is_file():
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 r['full_primary_audit_record']=file_record(f);r['full_primary_audit']=json.loads(f.read_bytes())
print(json.dumps(r))
