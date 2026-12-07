from pathlib import Path
import os,sys,json,subprocess,hashlib,traceback,unittest,io,shutil
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;b=json.loads((C/'bootstrap.json').read_bytes());log=(C/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
try:
 if hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()!=b['worker_sha256']:raise ValueError('single_recognition_bootstrap_changed')
 A=Path(b['actor']);sys.path.insert(0,str(C));from restore import restore_repository
 def git(directory,*args,raw=None):
  p=subprocess.run(['git','-C',str(directory),'-c','core.autocrlf=false','-c','gc.auto=0','-c','maintenance.auto=false',*args],input=raw,capture_output=True,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW,env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'})
  if p.returncode:raise RuntimeError('recognition_source_restore_git:'+p.stderr.decode('utf8',errors='replace')[-2000:])
  return p.stdout
 receipt=restore_repository(A,json.loads((C/'projection.json').read_bytes()),C,git_command=git);sys.path.insert(0,str(A));(C/'source-restored.json').write_text(json.dumps(receipt,indent=2)+'\n','utf8')
 os.environ['TIMELEARNER_RECOGNITION_WORKER']=str(A/'Scripts/StructTrain/TimeLearner/windows_audited_pair_recognition.py');suite=unittest.defaultTestLoader.loadTestsFromName(b['test_module']);buf=io.StringIO();result=unittest.TextTestRunner(stream=buf,verbosity=2).run(suite);(C/'declaration-tests.log').write_text(buf.getvalue(),'utf8');record=dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),expected_test_ids=b['expected_test_ids']);(C/'declaration-tests.json').write_text(json.dumps(record,indent=2)+'\n','utf8')
 if not result.wasSuccessful()or result.skipped or result.testsRun!=11:raise ValueError('single_recognition_exact11_declarations_failed')
 from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json,source_closure
 from Scripts.StructTrain.TimeLearner.windows_audited_pair_recognition import run
 import Scripts.StructTrain.TimeLearner.windows_process as backend
 B=Path(b['base']);S=B/'jobs/Win14-inhibition-Branch-Ns-Gen-both-20261203-r2';N=S/'train/native';audit=B/'jobs/win14-inhibition-branch-ns-retained-audit-20261203-r1/Branch-Ns-Gen-both';execution=json.loads((N/'execution.json').read_bytes());proof=json.loads((audit/'result.json').read_bytes());q=json.loads((C/'recognition-template.json').read_bytes());CC=B/'controls'/q['job_id'];CC.mkdir();(CC/'.gitattributes').write_bytes(b'* -text\n');shutil.copyfile(C/'patterns.json',CC/'patterns.json')
 wrapper="from pathlib import Path\nimport sys\nsys.dont_write_bytecode=True\nsys.path.insert(0,"+repr(str(A))+")\nfrom Scripts.StructTrain.TimeLearner.windows_audited_pair_recognition import run\nrun(Path(__file__).resolve().parent)\n";(CC/'worker.py').write_text(wrapper,'utf8')
 old_runtime=B/'controls/Win14-inhibition-Branch-Ns-Gen-both-20261203-r2/console-runtime.json';rt=json.loads(old_runtime.read_bytes());old_backend=rt['windows_backend'];actual=file_record(Path(backend.__file__))
 if old_backend['sha256']!=actual['sha256']or old_backend['size']!=actual['size']:raise ValueError('recognition_backend_bytes_differ')
 rt['windows_backend']=actual;rt['runtime_identity']=runtime_content_identity(rt);rt['runtime_fingerprint']=digest_json(rt['runtime_identity']);(CC/'console-runtime.json').write_text(json.dumps(rt,indent=2)+'\n','utf8')
 q['runtime']=file_record(CC/'console-runtime.json');q['cases']={'Branch-Ns-Gen-both':dict(execution=file_record(N/'execution.json'),package=file_record(N/execution['package_path']),full_audit=file_record(audit/'full-primary-audit.json'),audit_terminal=file_record(audit/'result.json'),process=file_record(S/'train/process/result.json'),owner=file_record(S/'train/process/owned-process.json'),model_revision=execution['model_revision'],training_outcome=execution['training_outcome'],completed_boundary=execution['completed_boundary'])};q['worker_sha256']=file_record(CC/'worker.py')['sha256'];q['patterns_sha256']=file_record(CC/'patterns.json')['sha256'];(CC/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
 for args in [('init','-q'),('add','.'),('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Actual recognition of audited stopped Branch Ns Gen Both with unchanged Native limits')]:git(CC,*args)
 (C/'prepared-recognition.json').write_text(json.dumps(dict(controls=str(CC),commit=git(CC,'rev-parse','HEAD').decode().strip(),request=file_record(CC/'request.json'),runtime=q['runtime'],declaration_tests=record),indent=2)+'\n','utf8')
 run(CC)
except BaseException as e:
 (C/'bootstrap-failure.json').write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True,new_Train=False),indent=2)+'\n','utf8');raise
