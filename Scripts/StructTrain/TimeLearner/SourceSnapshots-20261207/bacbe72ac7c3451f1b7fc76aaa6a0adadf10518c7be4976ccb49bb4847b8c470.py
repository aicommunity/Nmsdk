from pathlib import Path
import datetime,hashlib,io,json,os,shutil,sys,time,traceback,unittest
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,applied_loader_environment
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job,run_job
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.capacitance_training import declare_job
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();assert shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes'];before=_source_snapshot(A,q['actor_commit']);runtime=Path(q['runtime']);rr=file_record(runtime);assert rr['sha256']==q['runtime_sha256'];rt=load(runtime);assert source_closure(Path(q['sdk']))==rt['source_closure'];verify_runtime(rt);original=load(C/'original-job.json');previous=load(C/'original-initial-state.json');origin=load(C/'original-origin.json')
for name,r in origin.items():
 raw=(C/('original-'+name)).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
assert previous['configuration_sha256']==digest(original['configuration'])and previous['training_started']is False and previous['dynamics_checkpoint']is False;jobs={}
for role,factor in [('C-On',q['capacitance_factor']),('C-Off',dict(kind='timelearner_capacitance_search_factor',schema_version=1,enabled=False,maximum_relative_change=0,search=None))]:
 jobs[role]=load(C/(role+'-job.json'));assert jobs[role]==declare_job(original,q['job_id']+'-'+role,factor);validate_job('train',jobs[role])
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(Path(q['sdk']),'read'),(Path(rt['executable']['path']).parent,'read'),(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=q['maximum_output_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));started=time.monotonic();last=[0.];groups=[]
def monitor(state=None):
 if time.monotonic()-last[0]<2:return
 last[0]=time.monotonic()
 if(C/'cancel.request').exists():raise RuntimeError('Branch_Rs_C_pair_cancel_requested')
 if time.monotonic()-started>q['whole_wall_seconds']:raise RuntimeError('Branch_Rs_C_pair_whole_wall_budget')
 if shutil.disk_usage(B).free<q['minimum_free_bytes']:raise RuntimeError('Branch_Rs_C_pair_disk_floor')
 if _allocated_output_bytes(O)>q['maximum_output_bytes']:raise RuntimeError('Branch_Rs_C_pair_output_budget')
 pool.heartbeat(lease['token'],ttl_seconds=900)
try:
 stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_capacitance_training');r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);tests=dict(testsRun=r.testsRun,skipped=len(r.skipped),errors=len(r.errors),failures=len(r.failures),successful=r.wasSuccessful(),log=stream.getvalue());write(O/'capacitance-declaration-tests.json',tests);assert tests['successful']and tests['testsRun']==6 and not tests['skipped'];results=[]
 with applied_loader_environment(rt):
  for role in ['C-On','C-Off']:
   case=O/role;case.mkdir();job=jobs[role];jp=C/(role+'-job.json');(O/'progress.json').write_text(json.dumps(dict(role=role,phase='native-preflight',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10));pre=case/'preflight';groups.append(pre/'process/contained');r=run_job('preflight',jp,None,runtime,pre,900,process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True),monitor=monitor);assert r['execution']=='completed'and r['validity']=='valid';initial=load(pre/'native/initial-state.json');assert initial['identity']==previous['identity']and initial['parameters']==previous['parameters'];write(case/'cold-start-accepted.json',dict(source_initial=origin['initial-state.json'],actual_initial=file_record(pre/'native/initial-state.json'),exact_effective_graph_and_parameters_preserved=True,training_started=False,scientific_verdict=None));monitor();dest=case/'train';dest.mkdir();groups.append(dest/'process/contained');(O/'progress.json').write_text(json.dumps(dict(role=role,phase='native-cold-train',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10));r=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-train',str(jp),'--timelearner-output',str(dest/'native')],Path(rt['executable']['path']).parent,dest/'process',q['per_case_native_wall_seconds'],memory_bytes=8*1024**3,tasks=64,cooperative_capture=True,monitor=monitor);write(dest/'process-result.json',r);assert r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured';ex=load(dest/'native/execution.json');assert ex['sha256']==digest({k:v for k,v in ex.items()if k!='sha256'})and ex['job_sha256']==job['sha256'];item=dict(role=role,native_execution=r['execution'],training_outcome=ex.get('training_outcome'),execution=file_record(dest/'native/execution.json'),full_primary_audit_pending=True,training_certificate_verified=False,classification_not_performed=True,scientific_verdict=None);results.append(item);write(case/'terminal.json',item)
 assert _source_snapshot(A,q['actor_commit'])==before and file_record(runtime)==rr;write(O/'terminal.json',dict(execution='completed',cases=results,same_runtime_used=True,new_cold_Train_attempts=2,full_primary_audit_pending=True,classification_not_performed=True,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
finally:
 if all(not(g/'request.json').is_file()or inspect(g)['all_processes_closed']for g in groups):pool.release(lease['token'],note='All declared Branch/Rs C-On/C-Off native groups closed. Full audits and recognition remain separate.')
