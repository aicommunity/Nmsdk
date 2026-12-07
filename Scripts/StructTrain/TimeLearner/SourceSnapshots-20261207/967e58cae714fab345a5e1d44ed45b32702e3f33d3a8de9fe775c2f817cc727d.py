from pathlib import Path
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
 old_runtime=B/'controls'/b['source_job']/'console-runtime.json'
 if file_record(old_runtime)['sha256']!=sourceq['runtime_sha256']:raise ValueError('source_runtime_changed')
 rt=json.loads(old_runtime.read_bytes());old=rt['windows_backend'];actual=file_record(Path(backend.__file__))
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
