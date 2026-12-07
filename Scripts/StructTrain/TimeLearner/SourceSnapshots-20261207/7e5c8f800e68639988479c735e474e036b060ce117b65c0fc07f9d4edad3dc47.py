from pathlib import Path
import os,sys,json,time,traceback,subprocess,hashlib,gzip,ctypes,shutil
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['worker_root']);O=B/'jobs'/q['job_id'];assert not O.exists();O.mkdir()
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
def write(n,v):
 p=O/n
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def load(p):return json.loads(Path(p).read_bytes())
def require(v,r):
 if not v:raise ValueError(r)
try:
 require(hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'],'H1_acceptance_worker_bytes_changed')
 A=Path(q['actor']);sys.path.insert(0,str(A))
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
 api,k=_kernel();h=k.OpenProcess(0x101000,False,os.getpid())
 try:write('owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 prior=B/'jobs'/q['predecessor_job'];started=time.monotonic()
 while True:
  require(time.monotonic()-started<q['maximum_wait_seconds'] and not(C/'cancel.request').exists(),'H1_build_wait_timeout_or_cancel')
  require(shutil.disk_usage(B).free>=32*1024**3,'H1_acceptance_disk_floor')
  if(prior/'failure.json').exists():raise RuntimeError('H1_candidate_SDK_build_failed')
  if(prior/'terminal.json').exists():
   require(load(prior/'terminal.json')['build_accepted'],'H1_candidate_build_not_accepted')
   if not live(api,k,load(prior/'owner.json')):break
  time.sleep(10)
 whole=api.create_job(None,'Local\\TimeLearner-H1-'+q['job_id']);api.check(whole)
 limits=api.Limits();limits.basic.flags=0x2000|0x200|0x8|0x20;limits.basic.processes=128;limits.basic.priority=0x4000;limits.job_memory=4*1024**3
 api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()))
 # Use only the fully built candidate's production modules after predecessor closure.
 S=Path(q['source_root']);sys.path.remove(str(A));sys.path.insert(0,str(S))
 for name in list(sys.modules):
  if name=='Scripts' or name.startswith('Scripts.'):del sys.modules[name]
 from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,build_flags,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
 from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
 from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
 import Scripts.StructTrain.TimeLearner.windows_process as backend
 before=_source_snapshot(S,q['source_commits']['.']);closure=source_closure(S)
 require({('.'if key=='root'else key):v['head']for key,v in closure.items()}==q['source_commits'],'H1_compiled_closure_differs')
 build=B/'jobs'/q['build_job'];require(load(build/'terminal.json')['build_accepted'],'H1_owned_build_terminal_missing')
 result=load(build/'build-result.json');require(result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed'],'H1_build_process_group_not_closed')
 runtime=Path(q['runtime_root']);flags=build_flags(Path(q['cmake_cache']))
 with gzip.open(build/'runtime-files.json.gz','rb')as f:inventory=json.load(f)
 for rel,record in inventory.items():
  p=runtime/rel;require(p.is_file()and p.stat().st_size==record['bytes']and file_record(p)['sha256']==record['sha256'],'H1_built_runtime_changed:'+rel)
 manifest=dict(schema_version=2,windows_source_root=str(S),source_closure=closure,executable=file_record(runtime/'Test_PulseLib_StorageComponents.exe'),app_ini=file_record(runtime/'NeuroModelerConsole.ini'),compiler=file_record(Path(flags['CMAKE_CXX_COMPILER'])),build_flags=flags,resolved_libraries=[file_record(runtime/p)for p in sorted(inventory)if p.lower().endswith('.dll')],loaded_process_files=None,windows_backend=file_record(Path(backend.__file__)))
 manifest['build_flags'].update(role='bounded_H1_native_acceptance',windows_backend_sha256=manifest['windows_backend']['sha256'])
 manifest['loader_environment']={key:os.environ.get(key)for key in('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')};manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);write('runtime.json',manifest);verify_runtime(manifest)
 spec=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(O/'runtime.json'),source_root=str(S),expected_test_ids=q['expected_test_ids'],maximum_wall_seconds=3600,asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=2*1024**3,maximum_processes=64),worker_lock=str(B/'locks/worker.lock'),artifact_directories={key:'artifact-'+str(i)for i,key in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
 write('gate.json',spec);gate=run_native_gate(O/'gate.json',O/'native-gate');write('gate-result.json',gate)
 require(gate['execution']=='completed'and gate['validity']=='valid'and gate['assertion_status']=='passed','H1_native_assertions_not_passed')
 require(gate['inventory']['expected']==gate['inventory']['observed']==12,'H1_native_inventory_differs')
 require(hashlib.sha256((C/'reader.py').read_bytes()).hexdigest()==q['reader_sha256'],'H1_reader_bytes_changed')
 with(O/'reader-stdout.log').open('xb')as out,(O/'reader-stderr.log').open('xb')as err:
  p=subprocess.run([sys.executable,'-B',str(C/'reader.py'),str(S),str(O/'native-gate/native'),str(O/'reader-result.json')],stdout=out,stderr=err,cwd=S,creationflags=subprocess.CREATE_NO_WINDOW,timeout=1200)
 reader=load(O/'reader-result.json');require(p.returncode==0 and reader['testsRun']==4 and reader['failures']==reader['errors']==reader['skipped']==0,'H1_independent_actual_corpus_reader_failed')
 require(_source_snapshot(S,q['source_commits']['.'])==before and source_closure(S)==closure,'H1_candidate_source_changed');verify_runtime(manifest)
 write('terminal.json',dict(execution='completed',validity='valid',native_tests=12,reader=reader,all_processes_closed=True,source_closure=closure,scientific_Train_added=False,primary_publication='pending',scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True,scientific_Train_added=False));raise
