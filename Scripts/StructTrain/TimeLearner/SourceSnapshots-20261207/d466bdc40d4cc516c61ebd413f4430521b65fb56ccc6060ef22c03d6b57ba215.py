from pathlib import Path
import os,sys,json,subprocess,hashlib,traceback,shutil
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;b=json.loads((C/'bootstrap.json').read_bytes());log=(C/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
def save(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def git(D,*args):
 p=subprocess.run(['git','-C',str(D),'-c','core.autocrlf=false',*args],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120)
 if p.returncode:raise RuntimeError('recognition_recovery_git:'+p.stderr.decode('utf8',errors='replace')[-1000:])
 return p.stdout
try:
 if hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()!=b['worker_sha256']:raise ValueError('recovery_worker_changed')
 B=Path(b['base']);A=Path(b['actor']);sys.path.insert(0,str(A))
 from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.windows_audited_pair_recognition import run
 import Scripts.StructTrain.TimeLearner.windows_process as backend
 if git(A,'rev-parse','HEAD').decode().strip()!=b['actor_commit']or git(A,'status','--porcelain','--untracked-files=all').strip():raise ValueError('recovery_actor_changed')
 oldC=B/'controls'/(b['previous_job']+'-prepare');failure=json.loads((oldC/'bootstrap-failure.json').read_bytes());assert failure['reason']=="KeyError('runtime')"
 assert not (B/'jobs'/b['previous_job']).exists()
 AO=B/'jobs'/(b['previous_job']+'-audit');at=json.loads((AO/'terminal.json').read_bytes());assert at['all_audits_passed']and at['all_owned_children_closed']
 S=B/'jobs'/b['source_job'];N=S/'train/native';ex=json.loads((N/'execution.json').read_bytes());SC=B/'controls'/b['source_job'];sq=json.loads((SC/'request.json').read_bytes());old_runtime=SC/'console-runtime.json'
 if file_record(old_runtime)['sha256']!=sq['runtime_sha256']:raise ValueError('original_runtime_changed')
 rt=json.loads(old_runtime.read_bytes());old=rt['windows_backend'];actual=file_record(Path(backend.__file__))
 if any(old[key]!=actual[key]for key in('size','sha256')):raise ValueError('backend_bytes_changed')
 CC=B/'controls'/b['job_id'];CC.mkdir();(CC/'.gitattributes').write_bytes(b'* -text\n');shutil.copyfile(C/'patterns.json',CC/'patterns.json')
 wrapper="from pathlib import Path\nimport sys\nsys.dont_write_bytecode=True\nsys.path.insert(0,"+repr(str(A))+")\nfrom Scripts.StructTrain.TimeLearner.windows_audited_pair_recognition import run\nrun(Path(__file__).resolve().parent)\n";ast_ready=compile(wrapper,str(CC/'worker.py'),'exec');(CC/'worker.py').write_text(wrapper,'utf8')
 rt['windows_backend']=actual;rt['runtime_identity']=runtime_content_identity(rt);rt['runtime_fingerprint']=digest_json(rt['runtime_identity']);save(CC/'console-runtime.json',rt)
 audit=AO/b['role'];q=json.loads((C/'recognition-template.json').read_bytes());q.update(job_id=b['job_id'],base=str(B),actor=str(A),actor_commit=b['actor_commit'],python=b['python'],runtime=file_record(CC/'console-runtime.json'),worker_sha256=file_record(CC/'worker.py')['sha256'],patterns_sha256=file_record(CC/'patterns.json')['sha256'])
 q['cases']={b['role']:dict(execution=file_record(N/'execution.json'),package=file_record(N/ex['package_path']),full_audit=file_record(audit/'full-primary-audit.json'),audit_terminal=file_record(audit/'result.json'),process=file_record(S/'train/process/result.json'),owner=file_record(S/'train/process/owned-process.json'),model_revision=ex['model_revision'],training_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'])};save(CC/'request.json',q)
 save(CC/'retained-first-preparation-failure.json',dict(original_failure=file_record(oldC/'bootstrap-failure.json'),full_audit_terminal=file_record(AO/'terminal.json'),new_Train=False,audit_repeated=False,first_attempt_Native_evaluation_started=False))
 for args in [('init','-q'),('add','.'),('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Recover recognition preparation from actual declared runtime; reuse passed audit')]:git(CC,*args)
 save(C/'prepared-recognition.json',dict(commit=git(CC,'rev-parse','HEAD').decode().strip(),request=file_record(CC/'request.json'),full_audit=file_record(audit/'full-primary-audit.json'),previous_failure=file_record(oldC/'bootstrap-failure.json'),new_Train=False))
 run(CC)
except BaseException as e:
 save(C/'bootstrap-failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True,new_Train=False));raise
