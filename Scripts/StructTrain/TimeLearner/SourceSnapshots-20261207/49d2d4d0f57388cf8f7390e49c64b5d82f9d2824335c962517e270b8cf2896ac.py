from pathlib import Path
import ctypes,datetime,hashlib,io,json,os,shutil,sys,threading,time,traceback,unittest,uuid
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);O=B/'jobs'/q['job_id'];log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import _group_closed
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job,audit_execution
from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
from Scripts.StructTrain.TimeLearner.native_gate import _environment
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.input_traversal import declare_input_traversal_job,POLICY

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
 parent=B/'controls'/q['awaited_parent'];previous=B/'jobs'/q['awaited_parent'];old_q4=B/'controls'/q['previous_unstarted_q4'];assert (old_q4/'failure.json').is_file() and not(B/'jobs'/q['previous_unstarted_q4']).exists();arc=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256']
 failure_record=file_record(parent/'failure.json');timeout_record=file_record(previous/'sequential/train/process-result.json');assert failure_record['sha256']==q['expected_parent_failure_sha256'] and timeout_record['sha256']==q['expected_sequential_timeout_record_sha256'];timeout=load(previous/'sequential/train/process-result.json');assert timeout['execution']=='timeout'and timeout['all_processes_closed']and timeout['runtime_provenance']=='not_captured'
 catalogue=arc/q['required_reader_catalogue'];reader=load(catalogue);assert reader['full_primary_audit_passed']and reader['training_outcome']=='budget_exhausted';source=reader['source_catalogues']['primary'];assert source['sha256']==q['required_old_primary_catalogue_sha256'];root=load(resolve(reader['bundle'],arc));assert root['archive_sha256']==reader['primary']['sha256']
 baseline=load(previous/'round-robin/train/process-result.json');assert baseline['execution']=='completed'and baseline['all_processes_closed']and baseline['runtime_provenance']=='loaded_files_captured';owned=[load(previous/role/phase/'process/owned-process.json')for role in ['round-robin','sequential']for phase in ['preflight','train']];assert all(_group_closed(api,k,v)for v in owned),'previous_native_groups_not_closed'
 write(C/'dependency-acceptance.json',dict(parent_failure=failure_record,sequential_timeout=timeout_record,independent_reader_catalogue=file_record(catalogue),old_roundrobin_full_primary_audit_passed=True,previous_native_groups_reobserved_closed=True,new_cold_Train_not_a_retry=True,unrelated_sequential_case_not_required_to_converge=True,scientific_verdict=None))
 assert shutil.disk_usage(B).free>q['minimum_free_bytes']+q['maximum_output_bytes'];before=_source_snapshot(A,q['actor_commit']);runtime=Path(q['runtime']);rr=file_record(runtime);assert rr['sha256']==q['runtime_sha256'];rt=load(runtime);assert source_closure(Path(q['sdk']))==rt['source_closure'];verify_runtime(rt);original=load(C/'original-job.json');previous=load(C/'original-initial-state.json');origin=load(C/'original-origin.json')
 for name in ['job.json','initial-state.json']:
  raw=(C/('original-'+name)).read_bytes();r=origin['files'][name];assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
 assert previous['configuration_sha256']==digest(original['configuration'])and previous['training_started']is False and previous['dynamics_checkpoint']is False
 jobs={}
 for role,policy in [('round-robin-q4',POLICY)]:
  jobs[role]=load(C/(role+'-job.json'));assert jobs[role]==declare_input_traversal_job(original,q['job_id']+'-'+role,policy=policy,candidates_per_visit=4);validate_job('train',jobs[role])
 O.mkdir();thread=threading.Thread(target=watch,daemon=True);thread.start();stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_input_traversal');r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);tests=dict(testsRun=r.testsRun,skipped=len(r.skipped),errors=len(r.errors),failures=len(r.failures),successful=r.wasSuccessful(),log=stream.getvalue());write(O/'traversal-codec-tests.json',tests);assert tests['successful']and tests['testsRun']>=10 and not tests['skipped'];results=[]
 with _environment({key:rt['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  write(O/'cli.json',inspect_native_cli(rt,['preflight','train'],evidence_output=O))
  for role in ['round-robin-q4']:
   job=jobs[role];jp=C/(role+'-job.json');case=O/role;case.mkdir();pre=case/'preflight';pre.mkdir();(C/'progress.json').write_text(json.dumps(dict(role=role,phase='native-preflight',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10))
   r=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-preflight',str(jp),'--timelearner-output',str(pre/'native')],Path(rt['executable']['path']).parent,pre/'process',memory_bytes=8*1024**3,maximum_processes=64,maximum_wall_seconds=900,lock_file=B/'locks/worker.lock',cooperative_capture=True,monitor=guard);write(pre/'process-result.json',r)
   if not(r['execution']=='completed'and r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured'):raise RuntimeError('preflight_execution_or_provenance_failed:'+repr(r))
   audit=audit_execution('preflight',pre/'native',job);write(pre/'audit.json',audit);initial=load(pre/'native/initial-state.json');assert initial['identity']==previous['identity']and initial['parameters']==previous['parameters'];write(case/'cold-start-accepted.json',dict(source_initial_state=q['source_initial'],actual_initial_state=file_record(pre/'native/initial-state.json'),exact_effective_graph_and_parameters_preserved=True,training_started=False,scientific_verdict=None));guard();dest=case/'train';dest.mkdir();(C/'progress.json').write_text(json.dumps(dict(role=role,phase='native-cold-train',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10))
   r=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-train',str(jp),'--timelearner-output',str(dest/'native')],Path(rt['executable']['path']).parent,dest/'process',memory_bytes=8*1024**3,maximum_processes=64,maximum_wall_seconds=q['per_case_native_wall_seconds'],lock_file=B/'locks/worker.lock',cooperative_capture=True,monitor=guard);write(dest/'process-result.json',r)
   if not r['all_processes_closed']:raise RuntimeError('Native_group_closure_unproven:'+repr(r))
   if r['execution']!='completed' or r['runtime_provenance']!='loaded_files_captured':
    record=dict(role=role,native_execution=r['execution'],validity=r['validity'],reason=r['reason'],runtime_provenance=r['runtime_provenance'],training_outcome=None,training_outcome_unknown=True,native_execution_file_present=(dest/'native/execution.json').is_file(),process_result=file_record(dest/'process-result.json'),full_primary_audit_pending=True,training_certificate_verified=False,classification_not_performed=True,scientific_verdict=None);results.append(record);write(case/'terminal.json',record);continue
   ex=load(dest/'native/execution.json');assert ex['sha256']==digest({key:value for key,value in ex.items()if key!='sha256'})and ex['job_sha256']==job['sha256'];record=dict(role=role,native_execution=r['execution'],validity=r['validity'],training_outcome=ex.get('training_outcome'),execution=file_record(dest/'native/execution.json'),full_primary_audit_pending=True,training_certificate_verified=False,classification_not_performed=True,scientific_verdict=None);results.append(record);write(case/'terminal.json',record)
 assert _source_snapshot(A,q['actor_commit'])==before and file_record(runtime)==rr and not errors;write(C/'terminal.json',dict(execution=results[0]['native_execution'],controller_execution='completed',cases=results,same_runtime_used=True,full_primary_audit_pending=True,new_cold_Train_attempts=1,classification_not_performed=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,no_automatic_Native_retry=True));traceback.print_exc();raise
finally:stop.set()
