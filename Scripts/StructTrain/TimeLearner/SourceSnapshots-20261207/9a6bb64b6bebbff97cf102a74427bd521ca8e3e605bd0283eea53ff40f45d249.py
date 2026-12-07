from tl_remote_api_20261130 import *
import importlib.util,sys
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.input_traversal import declare_input_traversal_job,POLICY
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from copy import deepcopy
spec=importlib.util.spec_from_file_location('hidden',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
j='classic-rs-traversal-matched-cold-pair-win14-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();source=T/'Rs-cold-original-controls11-20261130'
for name in ['job.json','initial-state.json','origin.json']:shutil=__import__('shutil');shutil.copyfile(source/name,D/('original-'+name))
original=json.loads((source/'job.json').read_bytes());jobs={}
for role,policy in [('round-robin',POLICY),('sequential','sequential')]:
 job=declare_input_traversal_job(original,j+'-'+role,policy=policy,candidates_per_visit=1);(D/(role+'-job.json')).write_text(json.dumps(job,indent=2)+chr(10),'utf8');jobs[role]=job
normalized=[]
for job in jobs.values():
 v=deepcopy(job);v.pop('sha256');v['configuration'].pop('run_id');v['configuration']['search'].pop('input_traversal',None);normalized.append(v)
assert normalized[0]==normalized[1]
protocol=dict(kind='timelearner_Classic_Rs_matched_cold_traversal_pair',schema_version=1,ordered_cases=['round-robin','sequential'],only_algorithmic_factor='input_traversal',same_runtime_required=True,normalization='tip_resistance',physical_pattern_size=4,original_Train_is_not_resumed=True,common_job_without_run_id_and_traversal_sha256=digest(normalized[0]),captured_per_input=True,source_Train_outcome_not_reclassified=True,per_case_native_training_wall_seconds=33000,source_training_wall_seconds=32400,classification_not_yet_performed=True,scientific_verdict=None)
(D/'protocol.json').write_text(json.dumps(protocol,indent=2)+chr(10),'utf8')
w=r'''from pathlib import Path
import ctypes,datetime,hashlib,io,json,os,shutil,sys,threading,time,traceback,unittest,uuid
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);O=B/'jobs'/q['job_id'];log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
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
 assert shutil.disk_usage(B).free>q['minimum_free_bytes']+q['maximum_output_bytes'];before=_source_snapshot(A,q['actor_commit']);runtime=Path(q['runtime']);rr=file_record(runtime);assert rr['sha256']==q['runtime_sha256'];rt=load(runtime);assert source_closure(Path(q['sdk']))==rt['source_closure'];verify_runtime(rt);original=load(C/'original-job.json');previous=load(C/'original-initial-state.json');origin=load(C/'original-origin.json')
 for name in ['job.json','initial-state.json']:
  raw=(C/('original-'+name)).read_bytes();r=origin['files'][name];assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
 assert previous['configuration_sha256']==digest(original['configuration'])and previous['training_started']is False and previous['dynamics_checkpoint']is False
 jobs={}
 for role,policy in [('round-robin',POLICY),('sequential','sequential')]:
  jobs[role]=load(C/(role+'-job.json'));assert jobs[role]==declare_input_traversal_job(original,q['job_id']+'-'+role,policy=policy,candidates_per_visit=1);validate_job('train',jobs[role])
 O.mkdir();thread=threading.Thread(target=watch,daemon=True);thread.start();stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_input_traversal');r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);tests=dict(testsRun=r.testsRun,skipped=len(r.skipped),errors=len(r.errors),failures=len(r.failures),successful=r.wasSuccessful(),log=stream.getvalue());write(O/'traversal-codec-tests.json',tests);assert tests['successful']and tests['testsRun']>=10 and not tests['skipped'];results=[]
 with _environment({key:rt['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  write(O/'cli.json',inspect_native_cli(rt,['preflight','train'],evidence_output=O))
  for role in ['round-robin','sequential']:
   job=jobs[role];jp=C/(role+'-job.json');case=O/role;case.mkdir();pre=case/'preflight';pre.mkdir();(C/'progress.json').write_text(json.dumps(dict(role=role,phase='native-preflight',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10));r=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-preflight',str(jp),'--timelearner-output',str(pre/'native')],Path(rt['executable']['path']).parent,pre/'process',memory_bytes=8*1024**3,maximum_processes=64,maximum_wall_seconds=900,lock_file=B/'locks/worker.lock',cooperative_capture=True,monitor=guard);write(pre/'process-result.json',r);assert r['execution']=='completed'and r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured';audit=audit_execution('preflight',pre/'native',job);write(pre/'audit.json',audit);initial=load(pre/'native/initial-state.json');assert initial['identity']==previous['identity']and initial['parameters']==previous['parameters'];write(case/'cold-start-accepted.json',dict(source_initial_state=q['source_initial'],actual_initial_state=file_record(pre/'native/initial-state.json'),exact_effective_graph_and_parameters_preserved=True,training_started=False,scientific_verdict=None));guard();dest=case/'train';dest.mkdir();(C/'progress.json').write_text(json.dumps(dict(role=role,phase='native-cold-train',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10));r=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-train',str(jp),'--timelearner-output',str(dest/'native')],Path(rt['executable']['path']).parent,dest/'process',memory_bytes=8*1024**3,maximum_processes=64,maximum_wall_seconds=q['per_case_native_wall_seconds'],lock_file=B/'locks/worker.lock',cooperative_capture=True,monitor=guard);write(dest/'process-result.json',r);assert r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured';ex=load(dest/'native/execution.json');assert ex['sha256']==digest({key:value for key,value in ex.items()if key!='sha256'})and ex['job_sha256']==job['sha256'];record=dict(role=role,native_execution=r['execution'],training_outcome=ex.get('training_outcome'),execution=file_record(dest/'native/execution.json'),full_primary_audit_pending=True,training_certificate_verified=False,classification_not_performed=True,scientific_verdict=None);results.append(record);write(case/'terminal.json',record)
 assert _source_snapshot(A,q['actor_commit'])==before and file_record(runtime)==rr and not errors;write(C/'terminal.json',dict(execution='completed',cases=results,same_runtime_used=True,full_primary_audit_pending=True,new_cold_Train_attempts=2,classification_not_performed=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,no_automatic_Native_retry=True));traceback.print_exc();raise
finally:stop.set()
'''
ast.parse(w,feature_version=(3,14));(D/'worker.py').write_text(w,'utf8');q=dict(job_id=j,base='C:/Projects/TimeLearnerWorker',actor='C:/Projects/TimeLearnerWorker/source-generated-catalogue-20261130',actor_commit='7776d4a8a2e58e99725c81d5bd14d1cb97775cd3',sdk='C:/Projects/TimeLearnerWorker/source-tl0d-20261130',runtime='C:/Projects/TimeLearnerWorker/controls/classic-nsgen-cap32-win14-actual-test-20261130-frozen-test/runtime.json',runtime_sha256='4d0e93cfe94f70dcad614f681c50bf65de6b0a36119a90053096ff2da7602f38',source_initial=json.loads((source/'origin.json').read_bytes())['files']['initial-state.json'],per_case_native_wall_seconds=33000,whole_wall_seconds=70000,minimum_free_bytes=32*1024**3,maximum_output_bytes=6*1024**3,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(h.hidden_dispatch('14',q['base'],j,D,q['actor'],'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'))
