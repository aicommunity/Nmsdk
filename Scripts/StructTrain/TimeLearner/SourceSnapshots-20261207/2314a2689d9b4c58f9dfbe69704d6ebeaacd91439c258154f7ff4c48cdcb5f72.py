from pathlib import Path
import sys,os,json,traceback,time,shutil
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
from Scripts.StructTrain.TimeLearner.linux_physical_recognition_sequence import job_for
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.contained_process import inspect
p=l=None;N=O/'baseline';started=time.monotonic()
def require(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and file_record(C/'patterns.json')['sha256']==q['patterns_sha256'],'Fast3_Test_controls_changed')
 M=Path(q['source_model']);R=Path(q['runtime_manifest']);source_record=file_record(M);runtime_record=file_record(R);require(source_record==q['source_model_record'] and runtime_record==q['runtime_record'],'Fast3_original_model_or_runtime_changed');S=Path(q['sdk_source']);rt=json.loads(R.read_bytes());require(source_closure(S)==rt['source_closure'],'Fast3_Test_original_SDK_changed');before=_source_snapshot(Path(q['actor']),q['actor_commit'])
 import_terminal=Path(q['import_terminal']);require(file_record(import_terminal)==q['native_import_terminal'] and json.loads(import_terminal.read_bytes())['physical_roundtrip_verified'],'Fast3_native_import_not_verified')
 require(inspect(import_terminal.parent/'process/contained')['all_processes_closed'],'Fast3_import_process_live')
 p=Reservations.open_existing(B/'resource-reservations.sqlite3');l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in[(Path(q['actor']),'read'),(C,'read'),(S,'read'),(Path(rt['executable']['path']).parent,'read'),(M.parent,'read'),(O,'write')]],ttl_seconds=4800,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=2*1024**3))
 write('reservation.json',l);write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 model=json.loads(M.read_bytes());job=job_for(dict(q=dict(job_id=q['job_id'],patterns=json.loads((C/'patterns.json').read_bytes()))),'baseline',model);jp=O/'baseline-job.json'
 with jp.open('x',encoding='utf8')as f:json.dump(job,f,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 last=[0.]
 def guard(_=None):
  if time.monotonic()-last[0]<2:return
  last[0]=time.monotonic();require(time.monotonic()-started<4200 and not(C/'cancel.request').exists(),'Fast3_Test_cancel_or_wall');require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=2*1024**3,'Fast3_Test_disk_floor_or_budget');p.heartbeat(l['token'],ttl_seconds=4800)
 result=run_job('physical-model-evaluate',jp,M,R,N,3600,process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True),job_source_transport=TRANSPORT,monitor=guard)
 require(result['execution']=='completed' and result['validity']=='valid' and result['analysis']['frozen_model_verified'] and len(result['analysis']['metrics']['trials'])==8 and inspect(N/'process/contained')['all_processes_closed'],'Fast3_Test_not_complete_and_frozen')
 proposal=propose_physical_same_matrix_threshold(N/'native',job,model);write('threshold-proposal.json',proposal)
 require(file_record(M)==source_record and file_record(R)==runtime_record and _source_snapshot(Path(q['actor']),q['actor_commit'])==before and source_closure(S)==rt['source_closure'],'Fast3_Test_source_changed')
 write('terminal.json',dict(execution='completed',validity='valid_diagnostic_frozen_baseline',complete_observations=8,model_revision=model['model_revision'],counts=result['analysis']['metrics']['pooled_counts'],threshold_proposal=file_record(O/'threshold-proposal.json'),run_manifest=file_record(N/'run-manifest.json'),source_Native_provenance='incomplete_loaded_files',source_Native_execution='timeout',source_training_outcome='budget_exhausted',training_certificate_transferred=False,source_failure_preserved=True,no_new_Train=True,real_threshold_confirmation_pending=proposal['status']=='candidate',scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True,no_new_Train=True));raise
finally:
 if l is not None and(not(N/'process/contained/request.json').exists()or inspect(N/'process/contained')['all_processes_closed']):p.release(l['token'],note='Actual retained L8 DATA frozen baseline phase closed; source OOM/capture status retained')
