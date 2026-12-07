from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote,pack_controls
inputs=json.loads((T/'tl-Win14-R6-closed-build-inputs-20261202.json').read_bytes())
old=inputs['specification'];job='win14-physical-snapshot-r6-closed-acceptance-20261202'
D=T/(job+'-controls');assert not D.exists();D.mkdir()
request18=json.loads((T/'Jump12-physical-before-history-native18-20261202-r6-controls/request.json').read_bytes())
B='C:/Projects/TimeLearnerWorker';S=old['source_root'];O=B+'/jobs/'+job
audit=dict(kind='timelearner_closed_windows_build_audit',schema_version=2,worker_root=B,
 source_root=S,source_commit=old['source_commit'],original_build_output=old['output_root'],runtime_root=old['runtime_root'],
 installed_dependencies=old['installed_dependencies'],dependency_layout=old['dependency_layout'],
 namespace_git_blob=old['namespace_git_blob'],expected_source_files=old['expected_source_files'],
 worker_sha256=inputs['profile']['audit-closed-build.py']['sha256'],
 original_records={k:v['sha256']for k,v in inputs['original_records'].items()},
 expected_targets={k:v['sha256']for k,v in inputs['expected_targets'].items()},output_root=O+'-audit')
(D/'audit-spec.json').write_text(json.dumps(audit,indent=2)+'\n','utf8')
reader=(T/'Jump12-physical-before-history-native18-20261202-r6-controls/reader.py').read_bytes();(D/'reader.py').write_bytes(reader)
q=dict(kind='timelearner_windows_closed_sdk_acceptance',schema_version=1,worker_root=B,job_id=job,
 source_root=S,source_commit=old['source_commit'],runtime_root=old['runtime_root'],build_root=old['build_root'],
 original_build_output=old['output_root'],output_root=O,audit_output_root=O+'-audit',native_output_root=O+'-native',
 expected_test_ids=request18['expected_test_ids'],native_memory_bytes=6*1024**3,native_maximum_processes=32,native_maximum_wall_seconds=1800,
 python_executable='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',
 audit_specification_sha256=hashlib.sha256((D/'audit-spec.json').read_bytes()).hexdigest(),
 reader_sha256=hashlib.sha256(reader).hexdigest(),profile=inputs['profile'],
 original_build_accepted=False,original_failure_preserved=True,new_Train=False,new_Console_compilation=False,
 purpose='Existing closed-build audit, exact18 DATA4 native checks, exact5 real-corpus Python assertions; no new scientific condition.')
worker=r'''from pathlib import Path
import os,sys,json,hashlib,subprocess,datetime,traceback,ctypes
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
'''
worker=worker.replace('ctypes\n','ctypes,ctypes.wintypes\n')
ast.parse(worker);(D/'worker.py').write_text(worker,'utf8');q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest()
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
p=pack_controls(D,'Declare independent closed-build R6 audit and exact18 DATA4 plus5 corpus checks on Windows14')
p.update(job=job,worker_sha256=q['worker_sha256'])
script=r'''from pathlib import Path
import ast,base64,hashlib,json,subprocess
p=PAYLOAD;B=Path('C:/Projects/TimeLearnerWorker');C=B/'controls'/p['job'];assert not C.exists();C.mkdir()
raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256']
for args,inputbytes in [(['git','init','-q',str(C)],None),(['git','-C',str(C),'index-pack','--stdin'],raw),(['git','-C',str(C),'checkout','-qb','codex/declared-control',p['commit']],None)]:
 r=subprocess.run(args,input=inputbytes,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,r.stderr[-1500:]
assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==p['worker_sha256'];ast.parse((C/'worker.py').read_text('utf8'))
source=Path(json.loads((C/'request.json').read_bytes())['source_root'])
task=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name='TimeLearner-Win14-physical-r6-closed-acceptance-20261202',
 python_executable='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',worker_script=str(C/'worker.py'),worker_sha256=p['worker_sha256'],
 working_directory=str(B),controller_user='User',maximum_wall_seconds=10800)
(C/'hidden-task.json').write_text(json.dumps(task,indent=2)+'\n','utf8')
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(source/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1'),'-RequestPath',str(C/'hidden-task.json')],capture_output=True,text=True,encoding='utf8',timeout=40,creationflags=subprocess.CREATE_NO_WINDOW)
assert r.returncode==0,r.stderr[-1800:]
print(json.dumps(dict(control_commit=p['commit'],request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),task=json.loads(r.stdout))))
'''.replace('PAYLOAD',repr(p))
ast.parse(script)
d=remote('Win14-R6-closed-acceptance-20261202-dispatch','14',script,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',timeout=120)
saved=dict(request=q,audit_specification=audit,launch=d)
(T/'tl-Win14-R6-closed-acceptance-20261202-dispatch.json').write_text(json.dumps(saved,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(d,ensure_ascii=False))
