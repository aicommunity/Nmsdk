from pathlib import Path
import os,sys,json,hashlib,copy,subprocess,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)]
from tl_remote_api_20261130 import remote,pack_controls
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job
job='win14-physical-first-console-live-20261202-r4';D=T/(job+'-controls');assert not D.exists();D.mkdir()
B='C:/Projects/TimeLearnerWorker';S=B+'/source-ps-r6-20261202-r2'
worker=(R/'Scripts/StructTrain/TimeLearner/windows_physical_first_write_gate.py').read_bytes();(D/'worker.py').write_bytes(worker);ast.parse(worker)
rt=json.loads((T/'tl-L8-win14-runtime-preflight-20261202.json').read_bytes())
cases=[]
for branch in (False,True):
 for fault in (False,True):
  label=('branch-live' if branch else 'classic')+('-refusal' if fault else '-ok')
  source=T/('tl-L8-branch-live-proposed-job-20261202.json' if branch else 'tl-L8-classic-closed-cold9-job-20261202.json')
  d=json.loads(source.read_bytes());rid=job+'/'+label;d['configuration']['run_id']=rid
  if branch:
   live=d['finalization_plan'];live.pop('sha256');live['confirmation']['attempt_id']=rid;live['confirmation']['clock_id']=rid+'/clock'
   for i,t in enumerate(live['trials']):t['run_id']=rid;t['trial_id']=rid+'/'+str(i)
   live['sha256']=sha(live)
  d.pop('sha256');d['sha256']=sha(d)
  if not branch and not fault: d=json.loads((T/'win14-physical-first-console-live-20261202-r2-controls/classic-ok-job.json').read_bytes())
  for mode in ('preflight','train'):validate_job(mode,d)
  dest=D/(label+'-job.json');dest.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n','utf8')
  cases.append(dict(id=label,job_file=dest.name,job_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),live=branch,refuse_full_package_write=fault))
origin=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
q=dict(kind='timelearner_windows_physical_first_write_gate',schema_version=1,worker_root=B,source_root=S,source_commit='a888128ae2a84f72b89c063202cc3ad7bf1f9744',
 output_root=B+'/jobs/'+job,job_id=job,worker_sha256=hashlib.sha256(worker).hexdigest(),harness_origin_commit=origin,
 aggregate_memory_bytes=10*1024**3,native_memory_bytes=4*1024**3,native_maximum_wall_seconds=900,maximum_wall_seconds=7200,
 minimum_free_bytes=32*1024**3,maximum_output_bytes=1024**3,test_runtime=rt['test_runtime'],console_executable=rt['console_executable'],cases=cases)
retained=json.loads((T/'tl-focused2-14-20261202.json').read_bytes());old=B+'/jobs/win14-physical-first-console-live-20261202-r2'
q['retained_native']={label:dict(directory=old+'/'+label,process=retained[label+'-process.json'],runtime=retained['console-runtime.json']) for label in ('classic-ok','classic-ok-preflight')}
old_conversion=json.loads((T/'tl-L8-r3-conversion-records.json').read_bytes())
q['retained_conversion']={'classic-ok':dict(model=old_conversion['native/model.json'],terminal=old_conversion['terminal.json'],process=old_conversion['process-result.json'])}
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');p=pack_controls(D,'Declare exact four Console-Live write-refusal recovery cases and 32 frozen observations')
p.update(base=B,job=job,source=S,worker_sha256=q['worker_sha256'],python='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe')
s=r"""from pathlib import Path
import ast,base64,hashlib,json,sys,subprocess
p=PAYLOAD;B=Path(p['base']);C=B/'controls'/p['job'];assert not C.exists();assert not (B/'jobs'/p['job']).exists();C.mkdir()
raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256']
for args,inputbytes in [(['git','init','-q',str(C)],None),(['git','-C',str(C),'index-pack','--stdin'],raw),(['git','-C',str(C),'checkout','-qb','codex/declared-control',p['commit']],None)]:
 r=subprocess.run(args,input=inputbytes,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,r.stderr[-1500:]
assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==p['worker_sha256'];ast.parse((C/'worker.py').read_bytes())
sys.dont_write_bytecode=True;sys.path.insert(0,p['source'])
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job
q=json.loads((C/'request.json').read_bytes())
for case in q['cases']:
 path=C/case['job_file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==case['job_sha256']
 d=json.loads(path.read_bytes());validate_job('train',d);validate_job('preflight',d)
task=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name='TimeLearner-'+p['job'],python_executable=p['python'],worker_script=str(C/'worker.py'),worker_sha256=p['worker_sha256'],working_directory=str(B),controller_user='User',maximum_wall_seconds=7200)
(C/'hidden-task.json').write_text(json.dumps(task,indent=2)+'\n','utf8')
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(Path(p['source'])/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1'),'-RequestPath',str(C/'hidden-task.json')],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=40)
assert r.returncode==0,r.stderr.decode('utf8',errors='replace')[-1800:]
print(json.dumps(dict(control_commit=p['commit'],request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),source_jobs_validated=4,task=json.loads(r.stdout))))
""".replace('PAYLOAD',repr(p));ast.parse(s)
launch=remote('L8-console-live-write-gate-20261202','14',s,py=p['python']+' -X utf8',timeout=90)
(T/'tl-L8-console-live-write-gate-20261202-r4-dispatch.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8')
print(json.dumps(launch))
