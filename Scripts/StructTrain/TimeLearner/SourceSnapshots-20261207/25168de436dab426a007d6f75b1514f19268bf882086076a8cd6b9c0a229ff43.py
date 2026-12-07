from pathlib import Path
import os,sys,json,hashlib,subprocess,datetime,traceback,ctypes,ctypes.wintypes
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());O=Path(q['output_root']);O.mkdir(exist_ok=False)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
S=Path(q['source_root']);sys.path.insert(0,str(S))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
def write(name,value):return write_json_record(O/name,value,output_root=O)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def require(value,reason):
 if not value:raise ValueError(reason)
def command(label,args,wall):
 with (O/(label+'-stdout.log')).open('xb')as stdout,(O/(label+'-stderr.log')).open('xb')as stderr:
  r=subprocess.run([str(a)for a in args],cwd=S,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW,timeout=wall)
 write(label+'-process.json',dict(returncode=r.returncode,command=[str(a)for a in args]));require(r.returncode==0,label+'_nonzero_exit')
try:
 require(sha(C/'worker.py')==q['worker_sha256'],'controller_bytes_changed')
 require(sha(C/'audit-spec.json')==q['audit_specification_sha256'] and sha(C/'reader.py')==q['reader_sha256'],'control_input_bytes_changed')
 session=ctypes.wintypes.DWORD();require(ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(),ctypes.byref(session)),'session_readback_failed')
 write('owner.json',dict(pid=os.getpid(),session_id=session.value,executable=sys.executable,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
 for name,record in q['profile'].items():require(sha(Path(record['path']))==record['sha256'],'profile_changed:'+name)
 command('closed-build-audit',[q['python_executable'],'-B',Path(q['profile']['audit-closed-build.py']['path']),'--specification',C/'audit-spec.json','--worker-root',q['worker_root']],1900)
 A=Path(q['audit_output_root']);proof=json.loads((A/'audit.json').read_bytes())
 require(json.loads((A/'terminal.json').read_bytes())['audit_passed'] is True,'closed_build_audit_not_passed')
 require(proof['original_build_accepted'] is False and proof['original_execution']=='descendants_remaining','original_failure_lost')
 write('terminal.json',dict(execution='completed',validity='valid_closed_build_audit',audit=str(A),original_build_failure_preserved=True,new_Native_calls=0,scientific_worker_admitted=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),original_build_outcome_unchanged=True,no_automatic_Native_retry=True));raise
