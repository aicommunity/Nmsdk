from pathlib import Path
import os,sys,json,time,traceback,shutil
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A=Path(q['base']),Path(q['actor']);O=B/'readbacks'/q['job_id'];O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
from Scripts.StructTrain.TimeLearner.linux_physical_recognition_sequence import job_for
from Scripts.StructTrain.TimeLearner.windows_closed_training_recognition import evaluation_condition
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
p=l=None;groups=[];started=time.monotonic()
def require(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'patterns.json')['sha256']==q['patterns_sha256'],'Fast3_final_Test_control_changed')
 M=Path(q['source_model']['path']);R=Path(q['runtime']);rt=json.loads(R.read_bytes());require(file_record(M)==q['source_model'],'Fast3_final_frozen_threshold_model_changed');T=Path(q['threshold_terminal']['path']);require(file_record(T)==q['threshold_terminal'],'Fast3_native_threshold_terminal_changed');t=json.loads(T.read_bytes());require(t['execution']=='completed'and not t['calibration_confirmed']and t['threshold']==q['threshold'],'Fast3_native_threshold_candidate_not_ready')
 require(inspect(Path(t['native_terminal']['path']).parent/'process/contained')['all_processes_closed'],'Fast3_threshold_group_still_live');before=_source_snapshot(A,q['actor_commit']);S=Path(q['sdk']);require(source_closure(S)==rt['source_closure'],'Fast3_original_SDK_changed');p=Reservations.open_existing(B/'resource-reservations.sqlite3')
 l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in[(A,'read'),(C,'read'),(S,'read'),(M.parent,'read'),(Path(rt['executable']['path']).parent,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=q['controller_memory_bytes']+q['native_memory_bytes'],disk_bytes=q['maximum_output_bytes']))
 write('reservation.json',l);write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 model=json.loads(M.read_bytes());patterns=json.loads((C/'patterns.json').read_bytes());results=[];last=[0.]
 def guard(_=None):
  if time.monotonic()-last[0]<2:return
  last[0]=time.monotonic();require(time.monotonic()-started<q['maximum_wall_seconds']and not(C/'cancel.request').exists(),'Fast3_final_Test_cancel_or_wall');require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=q['maximum_output_bytes'],'Fast3_final_Test_disk_floor_or_budget');p.heartbeat(l['token'],ttl_seconds=1200)
 for phase in('confirmation','frozen-test'):
  guard();name=q['job_id']+'-'+phase;job=job_for(dict(q=dict(job_id=q['job_id'],patterns=patterns)),phase,model);jp=O/(phase+'-job.json')
  with jp.open('x',encoding='utf8')as f:json.dump(job,f,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
  condition=evaluation_condition(dict(job_id=q['job_id'],expected_job_sha256=q['original_Train_job_sha256'],native_evaluation_wall_seconds=q['native_wall_seconds']),job,rt);write(phase+'-condition.json',condition)
  write('progress.pending.json',dict(phase=phase,completed_phases=len(results),elapsed_seconds=time.monotonic()-started));os.replace(O/'progress.pending.json',O/'progress.json');N=O/phase;groups.append(N/'process/contained')
  result=run_job('physical-model-evaluate',jp,M,R,N,q['native_wall_seconds'],process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=q['native_memory_bytes'],tasks=64,cooperative_capture=True),job_source_transport=TRANSPORT,monitor=guard)
  require(result['execution']=='completed'and result['validity']=='valid'and result['analysis']['frozen_model_verified']and len(result['analysis']['metrics']['trials'])==8 and inspect(N/'process/contained')['all_processes_closed'],'Fast3_actual_confirmation_or_Test_incomplete');require(file_record(M)==q['source_model'],'Fast3_fixed_model_changed_during_Test')
  item=dict(phase=phase,counts=result['analysis']['metrics']['pooled_counts'],model_revision=model['model_revision'],effective_threshold=q['threshold'],complete_observations=8,frozen_model_verified=True,run_manifest=file_record(N/'run-manifest.json'),condition_fingerprint=condition['fingerprint'],scientific_verdict=None);write(phase+'-result.json',item);results.append(item)
 require(_source_snapshot(A,q['actor_commit'])==before and source_closure(S)==rt['source_closure'],'Fast3_final_Test_sources_changed')
 write('terminal.json',dict(execution='completed',validity='valid_diagnostic_confirmation_and_frozen_Test',phases=results,complete_observations=16,source_Train_Native_execution='timeout',source_Train_runtime_capture='incomplete_loaded_files',source_training_outcome='budget_exhausted',training_certificate_transferred=False,source_failure_preserved=True,Same_Matrix=True,independent_holdout=False,no_new_Train=True,real_threshold_candidate_observed=True,external_primary_publication_complete=False,independent_primary_reader_complete=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True,no_new_Train=True));raise
finally:
 if l is not None and all(not(g/'request.json').exists()or inspect(g)['all_processes_closed']for g in groups):p.release(l['token'],note='Actual retained Classic Ns Fast3 model confirmation and frozen Test owner closed; original timeout/capture status retained')
