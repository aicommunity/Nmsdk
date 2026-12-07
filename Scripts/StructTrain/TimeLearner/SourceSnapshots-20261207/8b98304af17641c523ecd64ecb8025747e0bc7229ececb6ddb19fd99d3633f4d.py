from pathlib import Path
import sys,os,json,hashlib,subprocess,traceback,shutil
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;b=json.loads((C/'bootstrap.json').read_bytes());log=(C/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
try:
 if hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()!=b['worker_sha256']or hashlib.sha256((C/'restore.py').read_bytes()).hexdigest()!=b['restore_sha256']:raise ValueError('inhibition_science_bootstrap_bytes_changed')
 A=Path(b['actor']);sys.path.insert(0,str(C));from restore import restore_repository
 def git(directory,*args,raw=None):
  p=subprocess.run(['git','-C',str(directory),'-c','core.autocrlf=false','-c','gc.auto=0','-c','maintenance.auto=false',*args],input=raw,capture_output=True,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW,env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'})
  if p.returncode:raise RuntimeError('restore_git:'+p.stderr.decode('utf8',errors='replace')[-2000:])
  return p.stdout
 receipt=restore_repository(A,json.loads((C/'projection.json').read_bytes()),C,git_command=git);(C/'source-restored.json').write_text(json.dumps(receipt,indent=2)+'\n','utf8');sys.path.insert(0,str(A))
 from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json,source_closure
 from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
 from Scripts.StructTrain.TimeLearner.windows_inhibition_train import run
 import Scripts.StructTrain.TimeLearner.windows_process as backend
 record=b['native12_terminal'];p=Path(record['path'])
 if file_record(p)!=record:raise ValueError('Win8_admission_changed')
 v=json.loads(p.read_bytes())
 if v['native_tests']!=12 or v['reader']!=dict(testsRun=4,failures=0,errors=0,skipped=0)or not v['all_processes_closed']:raise ValueError('Win8_admission_not_accepted')
 q=json.loads((C/'train-template.json').read_bytes());CC=Path(q['base'])/'controls'/q['job_id'];CC.mkdir();(CC/'.gitattributes').write_bytes(b'* -text\n')
 for n in ('accepted-gate.json','Linux-enabled-input0.csv','train-worker.py'):
  shutil.copyfile(C/n,CC/('worker.py'if n=='train-worker.py'else n))
 rt=json.loads((p.parent/'runtime.json').read_bytes());rt['executable']=file_record(Path(b['runtime_root'])/'NeuroModelerConsole.exe');rt['windows_backend']=file_record(Path(backend.__file__));rt['loaded_process_files']=None;rt['build_flags'].update(role='inhibition_scientific_Train',windows_backend_sha256=rt['windows_backend']['sha256']);rt['runtime_identity']=runtime_content_identity(rt);rt['runtime_fingerprint']=digest_json(rt['runtime_identity'])
 if source_closure(Path(rt['windows_source_root']))!=v['source_closure']:raise ValueError('Win8_admitted_SDK_changed')
 verify_runtime(rt);(CC/'console-runtime.json').write_text(json.dumps(rt,indent=2)+'\n','utf8');q['runtime_sha256']=file_record(CC/'console-runtime.json')['sha256'];q['controller_module']=file_record(A/'Scripts/StructTrain/TimeLearner/windows_inhibition_train.py');q['worker_sha256']=file_record(CC/'worker.py')['sha256'];q['accepted_Windows_native12']=record
 (CC/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');git(CC,'init','-q');git(CC,'add','.');git(CC,'-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Declare admitted Win8 Branch Rs Gen Both cold Train in existing finite20 block')
 (C/'prepared-train-controls.json').write_text(json.dumps(dict(path=str(CC),commit=git(CC,'rev-parse','HEAD').decode().strip(),request=file_record(CC/'request.json'),runtime=file_record(CC/'console-runtime.json')),indent=2)+'\n','utf8')
 run(CC/'request.json')
except BaseException as e:
 (C/'bootstrap-failure.json').write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True),indent=2)+'\n','utf8');raise
