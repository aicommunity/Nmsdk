from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,hashlib,datetime
B=Path('C:/Projects/TimeLearnerWorker');job='classic-rs-quarter-budget32-cold-win14-20261201';C=B/'controls'/job;P=B/'jobs'/job/'train';N=P/'native'
q=json.loads((C/'request.json').read_bytes());rt=json.loads(Path(q['runtime']['path']).read_bytes());out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
def record(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for chunk in iter(lambda:f.read(1024**2),b''):h.update(chunk)
 return dict(path=str(p),size=p.stat().st_size,sha256=h.hexdigest())
for name in ['limits-after.json','limits-before-exec.json','result.json']:
 p=P/'process'/name
 if p.is_file():out[name]=dict(record=record(p),value=json.loads(p.read_bytes()))
names=[p for p in N.iterdir()if p.is_file()];out['native_namespace']=dict(files=len(names),logical_bytes=sum(p.stat().st_size for p in names),csv_files=sum(p.suffix=='.csv'for p in names),json_trials=sum(p.name.startswith('train_stopped_trial_')and p.suffix=='.json'for p in names),raw_trial_files=sum(p.name.startswith('raw-trial-')for p in names),final_files={n:(N/n).is_file()for n in ['execution.json','train_stopped_state.json','train_stopped_state.json.pending','train_stopped_summary.json']})
e=P/'native.events-log'
if e.is_file():
 with e.open('rb')as f:head=f.read(600);f.seek(max(0,e.stat().st_size-2000));tail=f.read()
 out['events']=dict(record=record(e),head=head.decode('utf8',errors='replace'),tail=tail.decode('utf8',errors='replace'))
sdk=Path(rt['windows_source_root']);source=sdk/'App/NeuroModelerConsole/TimeLearnerTrainingJob.cpp';text=source.read_text('utf8')
out['runtime_source']=dict(runtime=q['runtime'],source_heads={k:v.get('head')for k,v in rt['source_closure'].items()if isinstance(v,dict)},training_cpp=record(source),saved_boundary_callback=('savedPackage=ready'in text),staged_state_write=('WriteStaged(output,packageName,ready)'in text))
out['train_request']=dict(record=record(C/'train-job.json'),configuration_schema=json.loads((C/'train-job.json').read_bytes())['configuration']['schema_version'])
print(json.dumps(out))
'''
r=remote('Win14-export-failure-bounded-20261202','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',timeout=45)
(T/'tl-Win14-export-failure-bounded-20261202.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(r,ensure_ascii=False))
