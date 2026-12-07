from pathlib import Path
import base64,ctypes,datetime,hashlib,io,json,os,shutil,subprocess,sys,threading,time,traceback,unittest,uuid
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);O=B/'jobs'/q['job_id'];log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log;sys.path.insert(0,str(A))
if not A.exists():
 p=q['tool_source_pack'];raw=base64.b64decode(p['base64'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['sha256'];A.mkdir()
 def install_git(*args,input=None):
  r=subprocess.run(['git','-C',str(A),*args],input=input,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
  if r.returncode:raise RuntimeError(dict(args=args,stderr=r.stderr.decode(errors='replace')[-3000:]))
  return r.stdout.decode().strip()
 install_git('init','-q');install_git('config','core.autocrlf','false');install_git('config','core.eol','lf');install_git('index-pack','--stdin',input=raw);(A/'.git/shallow').write_text(q['actor_commit']+chr(10));install_git('sparse-checkout','init','--cone');install_git('sparse-checkout','set','Scripts');install_git('checkout','--detach',q['actor_commit']);assert Path(install_git('rev-parse','--show-toplevel'))==A and install_git('rev-parse','HEAD')==q['actor_commit']and not install_git('status','--porcelain','--ignore-submodules=all','--untracked-files=all')
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job,audit_execution
from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
from Scripts.StructTrain.TimeLearner.native_gate import _environment
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.capacitance_training import declare_job as declare_C_job

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
errors=[];stop=threading.Event();started=time.monotonic()
def guard(state=None):
 if errors:raise RuntimeError('cold_pair_watchdog_failed:'+repr(errors))
 if time.monotonic()-started>q['whole_wall_seconds']:raise RuntimeError('cold_pair_whole_wall_budget')
 if(C/'cancel.request').exists():raise RuntimeError('cold_pair_cancel_requested')
 if shutil.disk_usage(B).free<q['minimum_free_bytes']:raise RuntimeError('cold_pair_disk_floor')
 total=sum(p.stat().st_size for p in O.rglob('*')if p.is_file())
 if total>q['maximum_output_bytes']:raise RuntimeError('cold_pair_output_budget')
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:
   errors.append(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc()));write(C/'watchdog-failure.json',errors[-1]);import _thread;_thread.interrupt_main();return
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerRsColdPair-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=128;limits.job_memory=11*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));handle=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(handle)))
 finally:k.CloseHandle(handle)
 assert shutil.disk_usage(B).free>q['minimum_free_bytes']+q['maximum_output_bytes'];before=_source_snapshot(A,q['actor_commit']);runtime=Path(q['runtime']);rr=file_record(runtime);assert rr['sha256']==q['runtime_sha256'];rt=load(runtime);original_runtime_fingerprint=rt['runtime_fingerprint'];backend=file_record(A/'Scripts/StructTrain/TimeLearner/windows_process.py');assert backend['sha256']==rt['windows_backend']['sha256']and backend['size']==rt['windows_backend']['size'];rt['windows_backend']=backend;rt['runtime_identity']=runtime_content_identity(rt);rt['runtime_fingerprint']=digest_json(rt['runtime_identity']);assert rt['runtime_fingerprint']==original_runtime_fingerprint;assert source_closure(Path(q['sdk']))==rt['source_closure'];verify_runtime(rt);original=load(C/'original-job.json');previous=load(C/'original-initial-state.json');origin=load(C/'original-origin.json')
 for name in ['job.json','initial-state.json']:
  raw=(C/('original-'+name)).read_bytes();r=origin['files'][name];assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
 assert previous['configuration_sha256']==digest(original['configuration'])and previous['training_started']is False and previous['dynamics_checkpoint']is False
 jobs={}
 for role,factor in [('C-On',q['capacitance_factor']),('C-Off',dict(kind='timelearner_capacitance_search_factor',schema_version=1,enabled=False,maximum_relative_change=0,search=None))]:
  jobs[role]=load(C/(role+'-job.json'));assert jobs[role]==declare_C_job(original,q['job_id']+'-'+role,factor);validate_job('train',jobs[role])
 O.mkdir();write(O/'native-runtime.json',rt);write(O/'runtime-rebinding.json',dict(original=file_record(runtime),new_runtime=file_record(O/'native-runtime.json'),unchanged_runtime_fingerprint=original_runtime_fingerprint,backend_bytes_unchanged=True,only_backend_path_rebound=True));thread=threading.Thread(target=watch,daemon=True);thread.start();stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_capacitance_training');r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);tests=dict(testsRun=r.testsRun,skipped=len(r.skipped),errors=len(r.errors),failures=len(r.failures),successful=r.wasSuccessful(),log=stream.getvalue());write(O/'capacitance-declaration-tests.json',tests);assert tests['successful']and tests['testsRun']>=6 and not tests['skipped'];results=[]
 with _environment({key:rt['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  write(O/'cli.json',inspect_native_cli(rt,['preflight','train'],evidence_output=O))
  for role in ['C-On','C-Off']:
   job=jobs[role];jp=C/(role+'-job.json');case=O/role;case.mkdir();pre=case/'preflight';pre.mkdir();(C/'progress.json').write_text(json.dumps(dict(role=role,phase='native-preflight',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10));r=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-preflight',str(jp),'--timelearner-output',str(pre/'native')],Path(rt['executable']['path']).parent,pre/'process',memory_bytes=8*1024**3,maximum_processes=64,maximum_wall_seconds=900,lock_file=B/'locks/worker.lock',cooperative_capture=True,monitor=guard);write(pre/'process-result.json',r);assert r['execution']=='completed'and r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured';audit=audit_execution('preflight',pre/'native',job);write(pre/'audit.json',audit);initial=load(pre/'native/initial-state.json');assert initial['identity']==previous['identity']and initial['parameters']==previous['parameters'];write(case/'cold-start-accepted.json',dict(source_initial_state=q['source_initial'],actual_initial_state=file_record(pre/'native/initial-state.json'),exact_effective_graph_and_parameters_preserved=True,training_started=False,scientific_verdict=None));guard();dest=case/'train';dest.mkdir();(C/'progress.json').write_text(json.dumps(dict(role=role,phase='native-cold-train',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10));r=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-train',str(jp),'--timelearner-output',str(dest/'native')],Path(rt['executable']['path']).parent,dest/'process',memory_bytes=8*1024**3,maximum_processes=64,maximum_wall_seconds=q['per_case_native_wall_seconds'],lock_file=B/'locks/worker.lock',cooperative_capture=True,monitor=guard);write(dest/'process-result.json',r);assert r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured';ex=load(dest/'native/execution.json');assert ex['sha256']==digest({key:value for key,value in ex.items()if key!='sha256'})and ex['job_sha256']==job['sha256'];record=dict(role=role,native_execution=r['execution'],training_outcome=ex.get('training_outcome'),execution=file_record(dest/'native/execution.json'),full_primary_audit_pending=True,training_certificate_verified=False,classification_not_performed=True,scientific_verdict=None);results.append(record);write(case/'terminal.json',record)
 assert _source_snapshot(A,q['actor_commit'])==before and file_record(runtime)==rr and not errors;write(C/'terminal.json',dict(execution='completed',cases=results,same_runtime_used=True,full_primary_audit_pending=True,new_cold_Train_attempts=2,classification_not_performed=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,no_automatic_Native_retry=True));traceback.print_exc();raise
finally:stop.set()
