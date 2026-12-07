from pathlib import Path
import sys,json,hashlib,subprocess,os,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;b=json.loads((C/'bootstrap.json').read_bytes());log=(C/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
try:
 if hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()!=b['worker_sha256'] or hashlib.sha256((C/'restore.py').read_bytes()).hexdigest()!=b['restore_sha256']:raise ValueError('inhibition_reader_bootstrap_bytes_changed')
 A=Path(b['actor']);sys.path.insert(0,str(C));from restore import restore_repository
 def git(directory,*args,raw=None):
  p=subprocess.run(['git','-C',str(directory),'-c','core.autocrlf=false','-c','gc.auto=0','-c','maintenance.auto=false',*args],input=raw,capture_output=True,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW,env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'})
  if p.returncode:raise RuntimeError('restore_git:'+p.stderr.decode('utf8',errors='replace')[-2000:])
  return p.stdout
 r=restore_repository(A,json.loads((C/'projection.json').read_bytes()),C,git_command=git)
 (C/'source-restored.json').write_text(json.dumps(r,indent=2)+'\n','utf8');sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.windows_closed_native_train_audit import run
 run(C/'request.json')
except BaseException as e:
 (C/'bootstrap-failure.json').write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True),indent=2)+'\n','utf8');raise
