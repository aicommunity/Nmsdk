from pathlib import Path
import sys,os,json,time,traceback,shutil,gc
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,S=map(Path,(q['base'],q['actor'],q['source']));O=B/'readbacks'/q['job_id'];O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,_write
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
p=l=None;begun=time.monotonic()
def require(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'retained_Train_reader_changed');before=_source_snapshot(A,q['actor_commit']);r=q['source_binding']
 require(r['source_group']['all_processes_closed'],'original_host_did_not_confirm_closure')
 for name in ('process','execution','job'):
  require(file_record(Path(r[name]['path']))==r[name],'retained_Train_source_record_changed:'+name)
 process=json.loads(Path(r['process']['path']).read_bytes());require(process['execution']=='completed' and process['runtime_provenance']=='loaded_files_captured' and process['all_processes_closed'],'retained_Train_native_capture_or_closure')
 require(shutil.disk_usage(B).free>=1536*1024**2,'retained_reader_disk_floor');p=Reservations.open_existing(B/'resource-reservations.sqlite3');l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in[(A,'read'),(C,'read'),(S,'read'),(O,'write')]],ttl_seconds=7200,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=64*1024**2))
 write('reservation.json',l);write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 snapshots=[]
 for rec in r['snapshot_records']:
  path=Path(rec['path']);require(file_record(path)==rec,'physical_snapshot_changed');model=json.loads(path.read_bytes());snapshots.append(dict(file=rec,audit=audit_physical_model_data(model),actual_parameters=model['parameters'],capture_record=model['capture_record']));del model;gc.collect()
 write('physical-snapshots.json',dict(snapshots=snapshots,original_Native_execution=process['execution'],original_source_execution_not_reclassified=True,new_Train=False,scientific_verdict=None))
 job=json.loads(Path(r['job']['path']).read_bytes());audit=audit_execution('train',S/'train/native',job);_write(O/'full-primary-audit.json',audit)
 require(audit['training_outcome']==q['source_training_outcome'] and audit['completed_boundary']==q['source_completed_boundary'],'source_training_outcome_changed');require(_source_snapshot(A,q['actor_commit'])==before,'retained_reader_source_changed')
 for name in ('process','execution','job'):require(file_record(Path(r[name]['path']))==r[name],'retained_Train_changed_after_read:'+name)
 write('terminal.json',dict(execution='completed',validity='valid_source_primary',full_native_Train_audit_passed=True,training_outcome=audit['training_outcome'],completed_boundary=audit['completed_boundary'],full_primary_audit=file_record(O/'full-primary-audit.json'),physical_snapshots=file_record(O/'physical-snapshots.json'),original_source_execution_not_reclassified=True,source_group_reobserved_on_original_host=r['source_group']['all_processes_closed'],original_group_not_reinspected_on_this_other_host=True,new_Train=False,new_Native_model_calls=0,recognition_complete=False,external_primary_publication_complete=False,wall_seconds=time.monotonic()-begun,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True,new_Train=False));raise
finally:
 if l is not None:p.release(l['token'],note='Retained completed inhibition Train production primary audit ended; no Native run')
