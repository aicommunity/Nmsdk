from pathlib import Path
import os,sys,json,hashlib,ast,subprocess,re
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');Droot=R/'Docs/StructTrain/TimeLearner'
inputs14=json.loads((T/'tl-Win14-R6-closed-acceptance-20261202-dispatch.json').read_bytes())
inputs8=json.loads((T/'tl-Windows-acceptance-diagnostic-inputs-8-20261202.json').read_bytes())
worker=r'''from pathlib import Path
import os,sys,json,hashlib,datetime,traceback,subprocess,ctypes,ctypes.wintypes
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());O=Path(q['output_root']);O.mkdir(exist_ok=False)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
A=Path(q['actor']);S=Path(q['source_root']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,build_flags,runtime_content_identity,digest_json,verify_runtime
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
import Scripts.StructTrain.TimeLearner.windows_process as backend
def write(name,value):return write_json_record(O/name,value,output_root=O)
def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
 if not value:raise ValueError(reason)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
try:
 require(sha(C/'worker.py')==q['worker_sha256'],'controller_bytes_changed')
 session=ctypes.wintypes.DWORD();require(ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(),ctypes.byref(session)),'session_readback_failed')
 write('owner.json',dict(pid=os.getpid(),session_id=session.value,executable=sys.executable,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
 api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearner-FiniteAcceptance-'+q['job_id']);api.check(whole)
 limits=api.Limits();limits.basic.flags=0x2000|0x200|0x8|0x20;limits.basic.processes=128;limits.basic.priority=0x4000;limits.job_memory=q['aggregate_memory_bytes']
 api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()))
 before=_source_snapshot(A,q['actor_commit']);closure=source_closure(S)
 require(closure==q['source_closure'],'compiled_source_closure_changed')
 if q['runtime_mode']=='closed_build':
  audit=Path(q['audit_root']);proof=load(audit/'audit.json');require(load(audit/'terminal.json')['audit_passed'] is True,'closed_build_audit_not_passed')
  require(proof['source_closure']==closure and proof['original_execution']=='descendants_remaining' and proof['original_build_accepted'] is False,'closed_build_scope_changed')
  require(file_record(audit/'audit.json')==q['audit_record'],'closed_build_receipt_changed')
  import importlib.util,gzip
  helper_spec=importlib.util.spec_from_file_location('checked_sdk_inventory',S/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/sdk-build.py');helper=importlib.util.module_from_spec(helper_spec);helper_spec.loader.exec_module(helper)
  with gzip.open(audit/'runtime-files.json.gz','rb')as f:inventory=json.load(f)
  runtime=Path(q['runtime_root']);require(helper.inventory(runtime)==inventory,'audited_runtime_changed')
  flags=build_flags(Path(q['cmake_cache']));manifest=dict(schema_version=2,windows_source_root=str(S),source_closure=closure,
   executable=file_record(runtime/'Test_PulseLib_StorageComponents.exe'),app_ini=file_record(runtime/'NeuroModelerConsole.ini'),
   compiler=file_record(Path(flags['CMAKE_CXX_COMPILER'])),build_flags=flags,
   resolved_libraries=[file_record(runtime/p)for p in sorted(inventory)if p.lower().endswith('.dll')],loaded_process_files=None)
  require(manifest['executable']==proof['targets']['Test_PulseLib_StorageComponents.exe'],'audited_test_executable_changed')
 else:
  path=Path(q['console_runtime']['path']);require(file_record(path)==q['console_runtime'],'original_console_runtime_changed');manifest=load(path)
  require(manifest['source_closure']==closure,'original_console_source_changed')
  manifest['executable']=file_record(Path(q['test_executable']['path']));require(manifest['executable']==q['test_executable'],'test_executable_changed')
  manifest['build_flags']=dict(manifest['build_flags']);manifest['loaded_process_files']=None
 backend_record=file_record(Path(backend.__file__));manifest['windows_backend']=backend_record
 manifest['build_flags'].update(role='declared_finite_native_acceptance',windows_backend_sha256=backend_record['sha256'])
 manifest['loader_environment']={key:os.environ.get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}
 manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
 write('runtime.json',manifest);verify_runtime(manifest)
 spec=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(O/'runtime.json'),source_root=str(S),
  expected_test_ids=q['expected_test_ids'],maximum_wall_seconds=q['native_maximum_wall_seconds'],asan_options='',cooperative_runtime_capture=True,
  process_limits=dict(memory_bytes=q['native_memory_bytes'],maximum_processes=64),worker_lock=str(Path(q['worker_root'])/'locks/worker.lock'),
  artifact_directories={key:'artifact-'+str(i)for i,key in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
 write('gate.json',spec);result=run_native_gate(O/'gate.json',O/'native-gate');write('gate-result.json',result)
 require(result['execution']=='completed' and result['validity']=='valid' and result['assertion_status']=='passed','declared_native_checks_not_passed')
 require(result['inventory']['expected']==result['inventory']['observed']==len(q['expected_test_ids']),'native_inventory_changed')
 python=None
 if q.get('reader_sha256'):
  require(sha(C/'reader.py')==q['reader_sha256'],'reader_bytes_changed')
  with (O/'python-reader-stdout.log').open('xb')as stdout,(O/'python-reader-stderr.log').open('xb')as stderr:
   r=subprocess.run([sys.executable,'-B',str(C/'reader.py'),str(S),str(O/'native-gate/native'),str(O/'python-reader.json')],cwd=S,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW,timeout=1800)
  require(r.returncode==0,'actual_corpus_reader_failed');python=load(O/'python-reader.json');require(python['testsRun']==5 and python['errors']==python['failures']==python['skipped']==0,'actual_corpus_inventory_changed')
 require(_source_snapshot(A,q['actor_commit'])==before and source_closure(S)==closure,'actor_or_compiled_source_changed')
 verify_runtime(manifest)
 write('terminal.json',dict(execution='completed',validity='valid',native_tests=len(q['expected_test_ids']),python_corpus_tests=python,
  actual_native_result=file_record(O/'native-gate/result.json'),junit=file_record(O/'native-gate/native.xml'),runtime=file_record(O/'runtime.json'),
  source_closure=closure,all_processes_closed=True,original_failures_preserved=True,new_Train=False,scientific_worker_admitted=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),original_failures_preserved=True,no_automatic_Native_retry=True))
 raise
'''
ast.parse(worker)
def prepare(ip,q,reader=None):
 job=q['job_id'];D=T/(job+'-controls');assert not D.exists();D.mkdir();(D/'worker.py').write_text(worker,'utf8')
 q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest()
 if reader is not None:(D/'reader.py').write_bytes(reader);q['reader_sha256']=hashlib.sha256(reader).hexdigest()
 (D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
 p=pack_controls(D,'Declare exact finite native acceptance scope without DATA input staging or a new scientific Train')
 p.update(job=job,worker_sha256=q['worker_sha256'],base=q['worker_root'],source=q['source_root'],python=q['python_executable'],task=q['task_name'])
 s=r'''from pathlib import Path
import ast,base64,hashlib,json,subprocess
p=PAYLOAD;B=Path(p['base']);C=B/'controls'/p['job'];assert not C.exists();C.mkdir()
raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256']
for args,inputbytes in [(['git','init','-q',str(C)],None),(['git','-C',str(C),'index-pack','--stdin'],raw),(['git','-C',str(C),'checkout','-qb','codex/declared-control',p['commit']],None)]:
 r=subprocess.run(args,input=inputbytes,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,r.stderr[-1500:]
assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==p['worker_sha256'];ast.parse((C/'worker.py').read_text('utf8'))
task=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name=p['task'],python_executable=p['python'],worker_script=str(C/'worker.py'),worker_sha256=p['worker_sha256'],working_directory=str(B),controller_user='User',maximum_wall_seconds=7200)
(C/'hidden-task.json').write_text(json.dumps(task,indent=2)+'\n','utf8')
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(Path(p['source'])/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1'),'-RequestPath',str(C/'hidden-task.json')],capture_output=True,text=True,encoding='utf8',timeout=40,creationflags=subprocess.CREATE_NO_WINDOW)
assert r.returncode==0,r.stderr[-1800:]
print(json.dumps(dict(control_commit=p['commit'],request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),task=json.loads(r.stdout))))
'''.replace('PAYLOAD',repr(p));ast.parse(s)
 return D,p,s

q14=inputs14['request'];B=q14['worker_root'];job14='win14-physical-snapshot-r6-native18-20261202-r2'
f14=json.loads((T/'tl-current-Windows-14-gates-20261202.json').read_bytes())['files'];audit=f14['win14-physical-snapshot-r6-closed-acceptance-20261202-audit/audit.json']
q14new=dict(kind='timelearner_declared_finite_native_gate',schema_version=1,job_id=job14,worker_root=B,
 task_name='TimeLearner-Win14-physical-r6-native18-20261202-r2',python_executable=q14['python_executable'],
 actor=q14['source_root'],actor_commit=q14['source_commit'],source_root=q14['source_root'],source_closure=audit['source_closure'],
 runtime_mode='closed_build',audit_root=B+'/jobs/win14-physical-snapshot-r6-closed-acceptance-20261202-audit',
 runtime_root=q14['runtime_root'],cmake_cache=q14['build_root']+'/CMakeCache.txt',output_root=B+'/jobs/'+job14,
 expected_test_ids=q14['expected_test_ids'],aggregate_memory_bytes=8*1024**3,native_memory_bytes=6*1024**3,native_maximum_wall_seconds=1800,
 original_failure='win14-physical-snapshot-r6-closed-acceptance-20261202/native18-stderr.log; unsupported empty DATA inputs in schema3; zero Native calls',new_Train=False)
# The audit record is resolved read-only below, before any dispatch.
rs=remote('Win14-passed-closed-audit-record-20261202','14',r'''from pathlib import Path
import hashlib,json
p=Path('C:/Projects/TimeLearnerWorker/jobs/win14-physical-snapshot-r6-closed-acceptance-20261202-audit/audit.json');b=p.read_bytes();print(json.dumps({'path':str(p),'size':len(b),'sha256':hashlib.sha256(b).hexdigest()}))
''',py=q14['python_executable'],timeout=30)
q14new['audit_record']=rs
ids8=[f'NativeModelEditor.{top}N{n}_{f}'for top in ['Classic','Branch']for n in [0,1]for f in [2000,20000]]
ids8 += [f'SingleRateBodyAndLt/ProfileGrowth.NativeGrowthAndXmlPreserveLearnedValuesAndSeparateLtPhysics/{i}'for i in range(4)]
ids8 += ['TimeLearnerModelArchive.RejectsLostGraphInformationEvenWithUpdatedFileHashes','NativePhysicalDataConversion.BranchN1UsesDeclaredReferenceDataAndNativeBounds','NativePostTuneOwnerPolicy.RetargetIsNotOverwrittenByRollback']
assert len(ids8)==15
rt=inputs8['runtime'];B8='D:/Projects/TimeLearnerWorker';job8='win8-finite-lifecycle-transfer15-20261202'
q8=dict(kind='timelearner_declared_finite_native_gate',schema_version=1,job_id=job8,worker_root=B8,
 task_name='TimeLearner-Win8-finite-transfer15-20261202',python_executable='C:/Python313/python.exe',
 actor=inputs8['actor'],actor_commit=inputs8['actor_commit'],source_root=rt['windows_source_root'],source_closure=rt['source_closure'],
 runtime_mode='existing_console',console_runtime=inputs8['runtime_reference'],test_executable=inputs8['native_test_executable'],
 output_root=B8+'/jobs/'+job8,expected_test_ids=ids8,aggregate_memory_bytes=8*1024**3,native_memory_bytes=4*1024**3,native_maximum_wall_seconds=1800,
 requirement_ids=['L4','L5','L6','L7'],scope='Exact growth, lost-graph, clipping and retarget assertions; existing positive transfer/continuation evidence is retained.',new_Train=False)
reader=(T/'Jump12-physical-before-history-native18-20261202-r6-controls/reader.py').read_bytes()
prepared=[('14',q14new,*prepare('14',q14new,reader)),('8',q8,*prepare('8',q8))]
declaration=dict(kind='timelearner_finite_lifecycle_and_platform_checks_declaration',schema_version=1,new_Train=False,
 original_scope_retained=True,new_requirements_added=False,Windows14=q14new,Windows8=q8,
 no_auto_retry=True,purpose='Close named acceptance gaps after assertion/source review; no blanket re-audit or requirement for scientific8/8.')
(Droot/'FiniteRemainingNativeChecks-20261202.json').write_text(json.dumps(declaration,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
for ip,q,D,p,s in prepared:
 launch=remote('finite-native-acceptance-'+ip+'-20261202-dispatch',ip,s,py=q['python_executable']+' -X utf8',timeout=90)
 value=dict(request=q,launch=launch);(T/('tl-finite-native-acceptance-'+ip+'-20261202-dispatch.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps(dict(host=ip,job=q['job_id'],launch=launch),ensure_ascii=False))
