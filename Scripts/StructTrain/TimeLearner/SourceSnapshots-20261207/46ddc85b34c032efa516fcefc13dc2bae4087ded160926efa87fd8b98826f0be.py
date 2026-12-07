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
 from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 spec=dict(kind='timelearner_windows_native_validation',schema_version=3,worker_root=q['worker_root'],
  source_root=q['source_root'],source_commit=q['source_commit'],runtime_root=q['runtime_root'],
  closed_build_audit=str(A),output_root=q['native_output_root'],
  audit_records={n:sha(A/n)for n in ['audit.json','terminal.json','runtime-files.json.gz']},
  worker_sha256=q['profile']['validate-native.py']['sha256'],cmake_cache=str(Path(q['build_root'])/'CMakeCache.txt'),
  expected_test_ids=q['expected_test_ids'],maximum_wall_seconds=q['native_maximum_wall_seconds'],
  process_limits=dict(memory_bytes=q['native_memory_bytes'],maximum_processes=q['native_maximum_processes']),
  gate_source_root=q['source_root'],gate_source_commit=q['source_commit'],data_inputs=[],
  artifact_directories={key:'artifact-'+str(i)for i,key in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
 write('native-specification.json',spec)
 command('native18',[q['python_executable'],'-B',Path(q['profile']['validate-native.py']['path']),'--specification',O/'native-specification.json','--worker-root',q['worker_root']],2300)
 N=Path(q['native_output_root']);require(json.loads((N/'terminal.json').read_bytes())['native_checks_passed'] is True,'native_checks_not_passed')
 command('python-corpus5',[q['python_executable'],'-B',C/'reader.py',S,N/'native-gate/native',O/'python-reader.json'],1800)
 reader=json.loads((O/'python-reader.json').read_bytes());require(reader['testsRun']==5 and reader['errors']==reader['failures']==reader['skipped']==0,'real_corpus_checks_not_passed')
 write('terminal.json',dict(execution='completed',validity='valid',native_tests=18,python_corpus_tests=reader,
  closed_build_audit=file_record(A/'audit.json'),native_terminal=file_record(N/'terminal.json'),
  native_runtime=file_record(N/'runtime.json'),native_junit=file_record(N/'native-gate/native.xml'),
  original_build_failure_preserved=True,scientific_worker_admitted=False,new_Train=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),original_build_outcome_unchanged=True,no_automatic_Native_retry=True))
 raise
