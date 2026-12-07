from pathlib import Path
import datetime,json,os,sys,threading,traceback,shutil,gc
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');A=Path(q['actor']);O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert not O.exists()and file_record(C/'worker.py')['sha256']==q['worker_sha256'];R=Path(q['restored']);P=R/'primary/Classic-Rs-Gen-2000Hz-train/native';proof=load(R.parent/'terminal.json');assert proof['execution']=='completed'and proof['archive_members_verified']==7135
N=P;job=load(N/'job.json');e=load(N/'execution.json');assert e['training_outcome']=='invalid_observation';files=[N/n for n in ['job.json','execution.json','train_stopped_summary.json','train_stopped_state.json']];bound={p.name:file_record(p)for p in files};assert shutil.disk_usage(B).free>=32*1024**3
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(R,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=10*1024**3,disk_bytes=256*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[]
def watch():
 while not stop.wait(10):
  try:assert shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=256*1024**2 and not(C/'cancel.request').exists();pool.heartbeat(lease['token'],ttl_seconds=600)
  except BaseException as x:errors.append(str(x));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 result=audit_execution('train',N,job);assert result['training_outcome']=='invalid_observation'and result['completed_boundary']is False;write(O/'production-audit.json',result);del result;gc.collect();assert not errors and bound=={p.name:file_record(p)for p in files}and _source_snapshot(A,q['actor_commit'])==before;s=load(N/'train_stopped_summary.json');write(O/'terminal.json',dict(execution='completed',full_primary_data_audit_passed=True,restored_archive_members=7135,source_model_revision=s['actual_model_revision'],source_model_epoch=s['model_epoch'],training_outcome=s['outcome'],reason=s['reason'],model_parameters=s['parameters'],source_files=bound,origin_kernel_not_reobserved_on_replay=True,source_unchanged=True,new_native_model_calls=0,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_retained=True,new_native_model_calls=0));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Closed independent archived Train reader; source archive, model and original scientific outcome unchanged.')
