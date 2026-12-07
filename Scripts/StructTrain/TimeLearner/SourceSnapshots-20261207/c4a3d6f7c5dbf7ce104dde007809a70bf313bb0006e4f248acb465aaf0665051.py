"""One real stock PSI Train through the production contained executor; full audit is deferred."""
from pathlib import Path
from copy import deepcopy
import gc,hashlib,json,os,shutil,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());b=Path('/media/user/Data/TimeLearnerRefactor');O=b/'readbacks'/q['job_id'];D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner')/q['job_id']
assert not O.exists()and not D.exists()and C==b/'requests'/q['job_id']and hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,applied_loader_environment
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.native_process_policy import execute_native,audit_contained_attempt
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job
from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
from Scripts.StructTrain.TimeLearner.stock_gen_psi_matrix import audit_dynamic_controls,audit_preflight,CASE_IDS
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner import contained_process as cp
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
controller=cp.inspect(Path(q['controller_directory']));assert not controller['all_processes_closed']and controller['binding']['initial_main_pid']==os.getpid()and controller['memory_max']==1024**3
for r in q['bound_inputs'].values():assert file_record(Path(r['path']))==r
old=load(q['admission_request']);a=Path(old['execution_root'])/'readbacks'/old['job_id'];shared=load(q['bound_inputs']['shared_admission']['path']);owner=load(shared['owner']['path'])
assert cp.inspect(Path(owner['controller_directory']))['all_processes_closed']
assert shared['runtime_fingerprint']==old['runtime_fingerprint']and old['runtime_fingerprint']==q['runtime_fingerprint']
for record in list(shared['preflights'].values())+[v for row in shared['controls'].values()for v in row.values()]:
 assert file_record(Path(record['path']))==record and cp.inspect(Path(record['path']).parent/'process/contained')['all_processes_closed']
runtime=load(old['runtime_manifest']['path']);executable=verify_runtime(runtime);assert runtime['runtime_fingerprint']==q['runtime_fingerprint']and source_closure(Path(old['sdk_source']))==runtime['source_closure']
pool=Reservations.open_existing(b/'resource-reservations-native34-aux-20261129.sqlite3');root=Reservations.open_existing(b/'root-volume-reservations.sqlite3');volume=Reservations.open_existing(b/'resource-reservations-disk2tb.sqlite3')
assert pool.capacity==dict(slots=1,memory_bytes=10*1024**3,disk_bytes=4*1024**3)
assert shutil.disk_usage(b).free>=20*1024**3 and shutil.disk_usage(D.parent).free>=20*1024**3
mem=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024;assert mem>=12*1024**3
lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(C,'read'),(Path(q['actor']),'read'),(Path(old['sdk_source']),'read'),(executable.parent,'read'),(a,'read'),(O,'write'),(D,'read')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=9*1024**3,disk_bytes=128*1024**2))
rootlease=root.reserve(q['job_id']+'-root',[dict(path=str(p),access='write')for p in(O,Path(q['controller_directory']).parent)],ttl_seconds=600,demands=dict(disk_bytes=128*1024**2))
disklease=volume.reserve(q['job_id']+'-data',[dict(path=str(D),access='write')],ttl_seconds=600,demands=dict(disk_bytes=4*1024**3))
O.mkdir();D.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],controller_directory=q['controller_directory'],controller_binding=controller['binding'],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
write(O/'reservations.json',dict(memory=lease,root=rootlease,data=disklease,release_policy='typed recovery only after this bound worker and every native group close; data/root additionally require verified external primary handoff'))
before=_source_snapshot(Path(q['actor']),q['actor_commit']);write(O/'source-before.json',before)
begun=time.monotonic();last_check=0.;initial_verified=False;process=None
def guard(state=None,force=False):
 global last_check,initial_verified
 now=time.monotonic()
 if not force and now-last_check<2:return
 last_check=now
 assert now-begun<43200 and not(C/'cancel.request').exists()
 assert shutil.disk_usage(b).free>=16*1024**3 and shutil.disk_usage(D.parent).free>=16*1024**3
 assert _allocated_output_bytes(O)+_allocated_output_bytes(Path(q['controller_directory']).parent)<=128*1024**2 and _allocated_output_bytes(D)<=4*1024**3
 for registry,row in[(pool,lease),(root,rootlease),(volume,disklease)]:registry.heartbeat(row['token'],ttl_seconds=600)
 if not initial_verified and(D/'native/initial-state.json').is_file():
  try:initial=load(D/'native/initial-state.json')
  except json.JSONDecodeError:
   if state is not None and not state.get('all_processes_closed',False):return
   raise
  assert initial['identity']['sha256']==initial_revision,'effective_initial_graph_differs_from_admitted_PSI_case'
  write(O/'actual-initial-graph-verified.json',dict(initial_state=file_record(D/'native/initial-state.json'),admitted_revision=initial_revision));initial_verified=True
try:
 jobs={name:load(a/(name+'.json'))for name in CASE_IDS}
 audit=audit_dynamic_controls(jobs,{n:{k:Path(v['path'])for k,v in row.items()}for n,row in shared['controls'].items()},preflight_manifests={n:Path(v['path'])for n,v in shared['preflights'].items()})
 assert audit['status']=='factor_response_observed_in_checked_data';write(O/'admission-reaudited.json',audit);del audit;gc.collect()
 case=q['admitted_case'];assert case in CASE_IDS;identity,_=audit_preflight(Path(shared['preflights'][case]['path']),jobs[case]);initial_revision=identity['sha256'];del identity
 assert file_record(C/'native-job.json')['sha256']==q['native_job_sha256']
 job=load(C/'native-job.json');validate_job('train',job)
 compare=deepcopy(job);compare['configuration']['run_id']=jobs[case]['configuration']['run_id'];compare.pop('sha256')
 assert compare=={k:v for k,v in jobs[case].items()if k!='sha256'}
 write(O/'native-job.json',job);write(O/'preflight.json',dict(admitted_case=case,expected_initial_revision=initial_revision,source_runtime=old['runtime_manifest'],runtime_fingerprint=q['runtime_fingerprint'],only_run_id_changed=True,full_primary_audit_deferred=True,scientific_verdict=None))
 write(O/'native-cli.json',inspect_native_cli(runtime,['train']));guard(force=True)
 policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=128,cooperative_capture=True)
 args=['--app-ini',str(Path(runtime['app_ini']['path']).resolve(strict=True)),'--timelearner-train',str(O/'native-job.json'),'--timelearner-output',str(D/'native')]
 with applied_loader_environment(runtime):process=execute_native(runtime,args,executable.parent,D/'process',39600,policy,monitor=guard)
 guard(force=True);assert cp.inspect(D/'process/contained')['all_processes_closed'];cp.stop(D/'process/contained')
 verify_runtime(runtime);assert source_closure(Path(old['sdk_source']))==runtime['source_closure']and _source_snapshot(Path(q['actor']),q['actor_commit'])==before
 write(O/'source-after.json',before)
 native=load(D/'native/execution.json')if(D/'native/execution.json').is_file()else None
 if process['execution']=='completed':
  assert initial_verified and process['runtime_provenance']=='loaded_files_captured';audit_contained_attempt(D/'process',runtime,policy,auditable=True)
 write(O/'terminal.json',dict(execution=process['execution'],validity='pending_full_primary_audit'if process['execution']=='completed'else'invalid_execution',
  admitted_case=case,initial_graph_verified=initial_verified,native_training_outcome=native.get('training_outcome')if native else None,
  native_execution_counts=native.get('native_execution_counts')if native else None,process_result=file_record(D/'process/result.json'),
  native_execution=file_record(D/'native/execution.json')if native else None,full_primary_audit_complete=False,external_archival_pending=True,
  calibration_run=False,Test_run=False,training_certificate_verified=False,resources_retained_for_explicit_closed_worker_recovery=True,scientific_verdict=None))
except BaseException as error:
 if(D/'process/contained/request.json').is_file():
  try:cp.stop(D/'process/contained')
  except BaseException:pass
 write(O/'failure.json',dict(reason=str(error),traceback=traceback.format_exc(),no_automatic_native_retry=True,all_reservations_retained_for_typed_recovery=True,source_retained=True,scientific_verdict=None));raise
