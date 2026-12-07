from pathlib import Path
import os,sys,json,subprocess,hashlib,ctypes,msvcrt,shutil,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,M=map(Path,[q['base'],q['actor'],q['output']]);sys.path.insert(0,q['bootstrap_actor']);log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live

def require(v,why):
 if not v:raise RuntimeError(why)
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write(chr(10))
def git(*args):return subprocess.check_output(['git','-C',str(A),*args],stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120)
lock=None
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and file_record(C/'test-runner.py')['sha256']==q['test_runner_sha256'],'control_bytes_changed');api,k=_kernel();require(not live(api,k,json.loads(Path(q['closed_publisher_owner']).read_bytes())),'previous_publisher_not_closed');require(not A.exists()and not M.exists()and shutil.disk_usage(B).free>=32*1024**3+64*1024**2,'new_bounded_metadata_test_required');api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearner-report-cache-timing-gate-4188');api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8|0x2000;limits.basic.processes=64;limits.job_memory=2*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));lock=(B/'locks/worker.lock').open('a+b');lock.seek(0)
 if (B/'locks/worker.lock').stat().st_size==0:lock.write(b'0');lock.flush();lock.seek(0)
 msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1);handle=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(handle)))
 finally:k.CloseHandle(handle)
 M.mkdir(parents=True);A.mkdir();raw=(C/'actor.pack').read_bytes();require(hashlib.sha256(raw).hexdigest()==q['actor_pack_sha256'],'declared_pack_changed');git('init','-q');git('config','core.autocrlf','false');git('config','core.eol','lf');subprocess.run(['git','-C',str(A),'index-pack','--stdin'],input=raw,check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120);(A/'.git/shallow').write_text(q['actor_commit']+chr(10));git('update-ref','refs/heads/codex/frozen',q['actor_commit']);git('symbolic-ref','HEAD','refs/heads/codex/frozen');git('sparse-checkout','init','--no-cone');git('sparse-checkout','set','--no-cone','/Scripts/');git('checkout','-q','codex/frozen')
 result=subprocess.run([sys.executable,'-B',str(C/'test-runner.py'),str(A),str(M)],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=240);(M/'stdout.txt').write_text(result.stdout,encoding='utf8');(M/'stderr.txt').write_text(result.stderr,encoding='utf8');report=json.loads((M/'test-report.json').read_bytes());require(result.returncode==0 and report['testsRun']==20 and report['skipped']==report['failures']==report['errors']==0,'metadata_gate_failed_or_skipped');require(shutil.disk_usage(B).free>=32*1024**3 and sum(p.stat().st_size for root in [A,M]for p in root.rglob('*')if p.is_file())<=64*1024**2,'metadata_gate_disk_bound');write(C/'terminal.json',dict(execution='completed',test_report=file_record(M/'test-report.json'),testsRun=20,skipped=0,failures=0,errors=0,source_namespace_unchanged=True,Native_calls=0))
except BaseException as e:
 write(C/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),Native_calls=0));raise
finally:
 if lock:
  try:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
  finally:lock.close()
