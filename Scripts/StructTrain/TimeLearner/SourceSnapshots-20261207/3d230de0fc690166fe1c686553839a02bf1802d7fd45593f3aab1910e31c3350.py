from pathlib import Path
import os,sys,json,hashlib,datetime,traceback,subprocess,ctypes,ctypes.wintypes,time,shutil
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());O=Path(q['output_root']);O.mkdir(exist_ok=False)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
A=Path(q['actor']);S=Path(q['source_root']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,build_flags,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,audit_junit,_environment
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
 started=time.monotonic()
 def guard(state=None):
  require(time.monotonic()-started<q['total_wall_seconds'],'profile_gate_wall_budget')
  require(shutil.disk_usage(Path(q['worker_root'])).free>=q['minimum_free_bytes'],'profile_gate_disk_floor')
  require(sum(p.stat().st_size for p in O.rglob('*') if p.is_file())<=q['maximum_output_bytes'],'profile_gate_output_budget')
 guard()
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
  artifact_directories={'TIMELEARNER_PROFILE_TEST_DIR':'profiles'})
 write('gate.json',spec);result=run_native_gate(O/'gate.json',O/'native-gate');write('gate-result.json',result)
 require(result['execution']=='completed' and result['validity']=='valid' and result['assertion_status']=='passed','declared_native_checks_not_passed')
 require(result['inventory']['expected']==result['inventory']['observed']==len(q['expected_test_ids']),'native_inventory_changed')
 profiles=O/'native-gate/test-artifacts/profiles'
 require({p.name for p in profiles.iterdir()}=={name+'.json'for name in q['profile_names']},'private_profile_archive_inventory')
 profile_records={p.name:file_record(p)for p in profiles.iterdir()}
 write('profile-archives.json',profile_records)
 import_results=[]
 for index,identity in enumerate(q['import_test_ids']):
  guard();directory=O/('fresh-import-'+str(index));directory.mkdir();native=directory/'native';native.mkdir()
  values={key:manifest['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}
  values.update({key:None for key in ARTIFACT_ENVIRONMENT});values.update(TIMELEARNER_ARCHIVE_TEST_DIR=str(profiles),TIMELEARNER_EXECUTION_OUTPUT=str(native),TIMELEARNER_COMPOSITE_OUTPUT=str(directory/'native-composite'),TIMELEARNER_COMPAT_BASELINE=None,TIMELEARNER_COMPAT_CHILD=None,TIMELEARNER_ARCHIVE_CHILD_INPUT=None,TIMELEARNER_ARCHIVE_CHILD_OUTPUT=None)
  with _environment(values):
   process=backend.execute(manifest,['--gtest_filter='+identity,'--gtest_output=xml:'+str(directory/'native.xml')],Path(manifest['executable']['path']).parent,directory/'process',memory_bytes=q['native_memory_bytes'],maximum_processes=64,maximum_wall_seconds=q['native_maximum_wall_seconds'],lock_file=Path(q['worker_root'])/'locks/worker.lock',cooperative_capture=True,monitor=guard)
  write('fresh-import-'+str(index)+'-process.json',process)
  require(process['execution']=='completed' and process['all_processes_closed'] and process['runtime_provenance']=='loaded_files_captured' and process['cooperative_capture']=='completed','fresh_private_profile_import_failed:'+identity)
  inventory=audit_junit(directory/'native.xml',[identity],full_names=True);require(inventory['assertion_status']=='passed','fresh_private_profile_import_assertion')
  require({p.name:file_record(p)for p in profiles.iterdir()}==profile_records,'profile_source_changed_on_import')
  import_results.append(dict(id=identity,inventory=inventory,process=file_record(O/('fresh-import-'+str(index)+'-process.json')),junit=file_record(directory/'native.xml')))
 guard();wave=dict(spec,expected_test_ids=q['waveform_test_ids']);write('waveform-gate.json',wave)
 waveform=run_native_gate(O/'waveform-gate.json',O/'waveform-gate');write('waveform-gate-result.json',waveform)
 require(waveform['execution']=='completed' and waveform['validity']=='valid' and waveform['assertion_status']=='passed' and waveform['inventory']['observed']==len(q['waveform_test_ids']),'private_legacy_waveform_controls_failed')
 waveform_directory=O/'waveform-gate/test-artifacts/profiles';waves={p.name:file_record(p)for p in waveform_directory.iterdir()}
 require(len(waves)==q['expected_waveform_csv'] and all(name.endswith('.csv')for name in waves),'profile_waveform_primary_inventory')
 write('waveform-primary.json',waves);write('fresh-import-results.json',dict(cases=import_results));guard()
 python=None
 if q.get('reader_sha256'):
  require(sha(C/'reader.py')==q['reader_sha256'],'reader_bytes_changed')
  with (O/'python-reader-stdout.log').open('xb')as stdout,(O/'python-reader-stderr.log').open('xb')as stderr:
   r=subprocess.run([sys.executable,'-B',str(C/'reader.py'),str(S),str(O/'native-gate/native'),str(O/'python-reader.json')],cwd=S,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW,timeout=1800)
  require(r.returncode==0,'actual_corpus_reader_failed');python=load(O/'python-reader.json');require(python['testsRun']==5 and python['errors']==python['failures']==python['skipped']==0,'actual_corpus_inventory_changed')
 require(_source_snapshot(A,q['actor_commit'])==before and source_closure(S)==closure,'actor_or_compiled_source_changed')
 verify_runtime(manifest)
 write('terminal.json',dict(execution='completed',validity='valid',native_tests=q['expected_total_tests'],profile_archives=profile_records,import_results=import_results,waveform_tests=len(q['waveform_test_ids']),waveform_csv_files=len(waves),python_corpus_tests=python,
  actual_native_result=file_record(O/'native-gate/result.json'),junit=file_record(O/'native-gate/native.xml'),runtime=file_record(O/'runtime.json'),
  source_closure=closure,all_processes_closed=True,original_failures_preserved=True,new_Train=False,scientific_worker_admitted=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),original_failures_preserved=True,no_automatic_Native_retry=True))
 raise
