from pathlib import Path
import datetime,hashlib,importlib.util,json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-candidate-cap-tools-win-dp6'));sys.dont_write_bytecode=True
p=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert hashlib.sha256(p.read_bytes()).hexdigest()=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();c=b/'controls/Classic-cap24-after-cap8-audit-dx26';job=b/'jobs/classic-n0-length4-cap24-dp17';r=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),control_files={},job_exists=job.exists(),owners=[],job_files={})
for n in ['owner.json','cap24-starting.json','terminal.json','exception.json']:
 p=c/n
 if p.is_file():r['control_files'][n]=json.loads(p.read_bytes())
if(c/'owner.json').is_file():r['supervisor_live']=live(api,k,json.loads((c/'owner.json').read_bytes()))
for p in job.rglob('owned-process.json'):
 o=json.loads(p.read_bytes());r['owners'].append(dict(owner=o,live=live(api,k,o)))
for n in ['preflight-accepted.json','cold-start-comparison.json','terminal.json','exception.json']:
 p=job/n
 if p.is_file():r['job_files'][n]=json.loads(p.read_bytes())
p=b/'controls/cap8-readonly-audit16-dx11/original-case/full-primary-audit.json';r['cap8_full_audit']=json.loads(p.read_bytes());native=b/'jobs/classic-n0-length4-cap8-dp17/train/native';r['cap8_native_top_files']=[dict(name=p.name,bytes=p.stat().st_size)for p in native.iterdir()if p.is_file()]
for n in ['train_stopped_summary.json','candidate-history.json']:
 p=native/n
 if p.is_file()and p.stat().st_size<200000:r[n]=json.loads(p.read_bytes())
print(json.dumps(r))
