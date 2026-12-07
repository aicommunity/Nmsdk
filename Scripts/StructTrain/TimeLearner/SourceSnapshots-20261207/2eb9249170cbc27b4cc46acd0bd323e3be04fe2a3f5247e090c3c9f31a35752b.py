from pathlib import Path
import os,sys,json,ast,hashlib,base64,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote,pack_controls
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
EC='ec6877dc31d5229c142e22148331ffe007476866'
P=T/'tl-single-recognition-ec687-Python-projection-20261203'
starter=(R/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1').read_bytes()
worker=r'''from pathlib import Path
import os,sys,json,subprocess,hashlib,traceback,shutil,time
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;b=json.loads((C/'bootstrap.json').read_bytes());log=(C/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
def save(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def git(directory,*args,raw=None):
 p=subprocess.run(['git','-C',str(directory),'-c','core.autocrlf=false','-c','gc.auto=0','-c','maintenance.auto=false',*args],input=raw,capture_output=True,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW,env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'})
 if p.returncode:raise RuntimeError('inhibition_recognition_git:'+p.stderr.decode('utf8',errors='replace')[-2000:])
 return p.stdout
try:
 if hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()!=b['worker_sha256']:raise ValueError('worker_changed')
 B=Path(b['base']);A=Path(b['actor']);sys.path.insert(0,str(C))
 if b['restore_actor']:
  from restore import restore_repository
  save(C/'source-restored.json',restore_repository(A,json.loads((C/'projection.json').read_bytes()),C,git_command=git))
 if git(A,'rev-parse','HEAD').decode().strip()!=b['actor_commit']or git(A,'status','--porcelain','--untracked-files=all').strip():raise ValueError('actor_not_clean_exact_commit')
 sys.path.insert(0,str(A))
 from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
 import Scripts.StructTrain.TimeLearner.windows_process as backend
 api,k=_kernel();S=B/'jobs'/b['source_job'];N=S/'train/native';sourceq=json.loads((B/'controls'/b['source_job']/'request.json').read_bytes());ex=json.loads((N/'execution.json').read_bytes());owner=json.loads((S/'train/process/owned-process.json').read_bytes());process=json.loads((S/'train/process/result.json').read_bytes())
 if live(api,k,owner)or process['execution']!='completed'or not process['all_processes_closed']or process['runtime_provenance']!='loaded_files_captured':raise ValueError('source_Native_not_closed')
 AC=B/'controls'/(b['job_id']+'-audit');AO=B/'jobs'/(b['job_id']+'-audit');AC.mkdir();(AC/'.gitattributes').write_bytes(b'* -text\n');module=A/'Scripts/StructTrain/TimeLearner/windows_closed_native_train_audit.py'
 aq=dict(kind='timelearner_windows_closed_native_train_audit',schema_version=1,job_id=b['job_id']+'-audit',worker_root=str(B),actor=str(A),actor_commit=b['actor_commit'],output_root=str(AO),cases=[dict(id=b['role'],native=str(N),job=file_record(S/'train-job.json'),execution=file_record(N/'execution.json'),process=file_record(S/'train/process/result.json'),training_outcome=ex['training_outcome'])],memory_bytes=6*1024**3,other_reserved_memory_bytes=0,minimum_free_bytes=32*1024**3,maximum_output_bytes=256*1024**2,maximum_case_wall_seconds=7200,maximum_wall_seconds=7500,worker_sha256=file_record(module)['sha256'])
 save(AC/'request.json',aq)
 for args in [('init','-q'),('add','.'),('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Audit retained complete inhibition Train without Native retry')]:git(AC,*args)
 save(C/'audit-controls.json',dict(commit=git(AC,'rev-parse','HEAD').decode().strip(),request=file_record(AC/'request.json')))
 with(C/'audit.stdout.log').open('xb')as so,(C/'audit.stderr.log').open('xb')as se:
  p=subprocess.Popen([b['python'],'-B',str(module),str(AC/'request.json')],cwd=A,stdout=so,stderr=se,creationflags=subprocess.CREATE_NO_WINDOW)
  save(C/'audit-child.json',dict(pid=p.pid,executable=b['python'],kind='bounded_read_only_Train_audit',new_Native_calls=0))
  code=p.wait(timeout=7800)
 if code:raise ValueError('retained_Train_full_audit_failed:'+str(code))
 terminal=json.loads((AO/'terminal.json').read_bytes())
 if not terminal['all_audits_passed']or not terminal['all_owned_children_closed']:raise ValueError('retained_full_audit_not_accepted')
 CC=B/'controls'/b['job_id'];CC.mkdir();(CC/'.gitattributes').write_bytes(b'* -text\n');shutil.copyfile(C/'patterns.json',CC/'patterns.json')
 wrapper="from pathlib import Path\nimport sys\nsys.dont_write_bytecode=True\nsys.path.insert(0,"+repr(str(A))+")\nfrom Scripts.StructTrain.TimeLearner.windows_audited_pair_recognition import run\nrun(Path(__file__).resolve().parent)\n";(CC/'worker.py').write_text(wrapper,'utf8')
 rt=json.loads(Path(sourceq['runtime']['path']).read_bytes());old=rt['windows_backend'];actual=file_record(Path(backend.__file__))
 if any(old[key]!=actual[key]for key in('size','sha256')):raise ValueError('backend_bytes_changed')
 rt['windows_backend']=actual;rt['runtime_identity']=runtime_content_identity(rt);rt['runtime_fingerprint']=digest_json(rt['runtime_identity']);save(CC/'console-runtime.json',rt)
 audit=AO/b['role'];q=json.loads((C/'recognition-template.json').read_bytes());q.update(job_id=b['job_id'],base=str(B),actor=str(A),actor_commit=b['actor_commit'],python=b['python'],runtime=file_record(CC/'console-runtime.json'),worker_sha256=file_record(CC/'worker.py')['sha256'],patterns_sha256=file_record(CC/'patterns.json')['sha256'])
 q['cases']={b['role']:dict(execution=file_record(N/'execution.json'),package=file_record(N/ex['package_path']),full_audit=file_record(audit/'full-primary-audit.json'),audit_terminal=file_record(audit/'result.json'),process=file_record(S/'train/process/result.json'),owner=file_record(S/'train/process/owned-process.json'),model_revision=ex['model_revision'],training_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'])};save(CC/'request.json',q)
 for args in [('init','-q'),('add','.'),('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Frozen recognition of retained audited inhibition state')]:git(CC,*args)
 save(C/'prepared-recognition.json',dict(controls=str(CC),commit=git(CC,'rev-parse','HEAD').decode().strip(),request=file_record(CC/'request.json'),runtime=q['runtime'],audit_result=file_record(audit/'result.json'),new_Train=False))
 from Scripts.StructTrain.TimeLearner.windows_audited_pair_recognition import run
 run(CC)
except BaseException as e:
 save(C/'bootstrap-failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True,new_Train=False));raise
'''
ast.parse(worker,feature_version=(3,10))
configs=[dict(ip='14',base='C:/Projects/TimeLearnerWorker',python='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',user='ryzen7-5825u\\user',source_job='Win14-inhibition-Branch-Ns-Gen-nextseg-20261203-r1',role='Branch-Ns-Gen-next_segment',job_id='win14-inhibition-branchns-nextseg-recognition-20261203-r1',restore_actor=False),dict(ip='8',base='D:/Projects/TimeLearnerWorker',python='C:/Python313/python.exe',user='minipc\\user',source_job='win8-inhibition-branch-rs-gen-both-20261203-r1',role='Branch-Rs-Gen-both',job_id='win8-inhibition-branchrs-both-recognition-20261203-r1',restore_actor=True)]
dispatch=r'''from pathlib import Path
import json,subprocess,hashlib,base64
p=PAYLOAD;B=Path(p['base']);C=B/'controls'/(p['job_id']+'-prepare');assert not C.exists();raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256'];C.mkdir()
flags=subprocess.CREATE_NO_WINDOW
for args,data in [(['git','init','-q',str(C)],None),(['git','-C',str(C),'index-pack','--stdin'],raw),(['git','-C',str(C),'checkout','-qb','codex/declared-control',p['commit']],None)]:
 r=subprocess.run(args,input=data,capture_output=True,creationflags=flags);assert not r.returncode,r.stderr
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(C/'start-hidden-python-task.ps1'),'-RequestPath',str(C/'launch.json')],capture_output=True,creationflags=flags,timeout=40)
(C/'dispatch-stdout.bin').write_bytes(r.stdout);(C/'dispatch-stderr.bin').write_bytes(r.stderr)
assert not r.returncode,repr(r.stderr)
print(json.dumps(dict(control_commit=p['commit'],launcher=r.stdout.decode('utf8',errors='replace'))))
'''
def one(q):
 q=dict(q,actor=q['base']+'/source-single-recognition-ec6877dc31d5-20261203',actor_commit=EC)
 D=T/(q['job_id']+'-prepare-controls');D.mkdir();(D/'worker.py').write_bytes(worker.encode());q['worker_sha256']=hashlib.sha256(worker.encode()).hexdigest();(D/'bootstrap.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
 for n in ('patterns.json','recognition-template.json'):(D/n).write_bytes((T/'win14-inhibition-branchns-both-recognition-20261203-r1-prepare-controls'/n).read_bytes())
 if q['restore_actor']:
  for n in('source.pack','projection.json','restore.py'):(D/n).write_bytes((P/n).read_bytes())
 (D/'start-hidden-python-task.ps1').write_bytes(starter)
 launch=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name='TimeLearner-'+q['job_id']+'-prepare',python_executable=q['python'],worker_script=q['base']+'/controls/'+q['job_id']+'-prepare/worker.py',worker_sha256=q['worker_sha256'],working_directory=q['base']+'/source-inhibition-science-a95ea782c641-20261203',controller_user=q['user'],maximum_wall_seconds=52000)
 (D/'launch.json').write_text(json.dumps(launch,indent=2)+'\n','utf8');p=pack_controls(D,'Retained inhibition full audit then real frozen recognition');p.update(base=q['base'],job_id=q['job_id']);r=remote(q['job_id']+'-dispatch',q['ip'],dispatch.replace('PAYLOAD',repr(p)),py=q['python']+' -X utf8',timeout=55);(T/(q['job_id']+'-dispatch.json')).write_text(json.dumps(dict(dispatch=r,bootstrap=q),indent=2)+'\n','utf8');return r
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
  for f in concurrent.futures.as_completed([ex.submit(one,q)for q in configs]):
   try:print(json.dumps(f.result()))
   except Exception as e:print(repr(e))
