from tl_remote_api_20261130 import *
j='Elder-quota-six-receipt-and-actual-DATA-recovery-20261130';D=T/(j+'-controls');D.mkdir();w=r'''from pathlib import Path
import datetime,gc,hashlib,json,os,shutil,sys,threading,time,traceback,subprocess
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/timelearner-refactor');M=B/'readbacks'/q['job_id'];data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');O=data/'experiments/timelearner'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];assert not M.exists()and not O.exists();assert load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3'
oldM=B/'readbacks/Elder-closed-quota-six-full-primary-audit-20261130-r3';oldO=data/'experiments/timelearner'/oldM.name;original=data/'experiments/timelearner/Cold-mode-matrix-Rs-quota-fr1392';matrix=load(original/'request.json');owner=load(oldM/'owner.json');proc=Path('/proc')/str(owner['pid']);assert not proc.exists()or proc.joinpath('stat').read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']);kernel=subprocess.check_output(['systemctl','--user','show',owner['unit']+'.service','-p','MainPID','-p','ControlGroup'],text=True);assert 'MainPID=0'in kernel
old=load(oldO/'result.json');assert old['execution']=='completed'and old['source_unchanged']and old['original_training_outcomes_unchanged']and old['new_native_model_calls']==0;assert len(old['cases'])==6 and {r['case']for r in old['cases']}==set(q['expected_cases']);assert shutil.disk_usage(B).free>=2*1024**3 and shutil.disk_usage(data).free>=32*1024**3
pool=Reservations.open_existing(Path(matrix['registry']));volume=Reservations.open_existing(Path(matrix['volume_registry']));lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(oldO,'read'),(oldM,'read'),(original,'read'),(M,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=10*1024**3,disk_bytes=32*1024**2));vol=None;thread=None;stop=threading.Event();errors=[]
try:
 vol=volume.reserve(q['job_id']+'-data',[dict(path=str(O),access='write')],ttl_seconds=600,demands=dict(disk_bytes=512*1024**2));M.mkdir();O.mkdir();write(M/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);write(M/'output.json',dict(output=str(O),source=str(oldO),new_native_model_calls=0))
 def watch():
  while not stop.wait(10):
   try:assert shutil.disk_usage(B).free>=2*1024**3 and shutil.disk_usage(data).free>=32*1024**3;assert _allocated_output_bytes(M)<=32*1024**2 and _allocated_output_bytes(O)<=512*1024**2;pool.heartbeat(lease['token'],ttl_seconds=600);volume.heartbeat(vol['token'],ttl_seconds=600)
   except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();settling=[]
 # Only the owned producer's already-closed derived result is allowed to settle.
 # Every original native input still uses the strict, single file_record below.
 stable=None;last=None
 for attempt in range(6):
  try:
   current=file_record(oldO/'result.json')
   if current==last:stable=current;break
   last=current
  except RuntimeError as e:settling.append(dict(attempt=attempt,reason=str(e)));last=None
  time.sleep(2)
 assert stable is not None and load(oldO/'result.json')==old
 write(O/'closed-producer-result-binding.json',dict(source_result=stable,stable_readbacks=2,settling=settling,original_failure_retained=file_record(oldM/'failure.json'),old_controller_kernel=kernel));results=[]
 for row in old['cases']:
  name=row['case'];N=original/name/'native';closed=inspect(original/name/'process/contained');assert closed['all_processes_closed'];a=load(oldO/(name+'-production-audit.json'));assert a['training_outcome']==row['training_outcome']and a['completed_boundary']is False and a['native_execution_verified']is True and row['full_primary_data_audit_passed']is True
  for role,rec in row['source_files'].items():assert file_record(Path(rec['path']))==rec
  exe=load(N/'execution.json');assert exe['model_revision']==row['model_revision']and exe['training_outcome']==row['training_outcome'];del a,exe;gc.collect();model=project_file(N/'train_stopped_state.json',O/(name+'-solo-DATA.json'),expected_bytes=row['source_files']['train_stopped_state.json']['size'],expected_sha256=row['source_files']['train_stopped_state.json']['sha256'],maximum_source_bytes=1024**3,maximum_output_bytes=128*1024**2);assert model['model_revision']==row['model_revision']and model['source_unchanged'];results.append(dict(case=name,training_outcome=row['training_outcome'],reason=row['reason'],model_revision=row['model_revision'],model_epoch=row['model_epoch'],parameters=row['parameters'],counters=row['counters'],full_primary_data_audit_passed=True,source_audit=file_record(oldO/(name+'-production-audit.json')),source_result=file_record(oldO/(name+'-result.json')),DATA=model,native_groups_closed=closed,new_native_model_calls=0));del model;gc.collect();pending=M/'progress.pending';write(pending,dict(stage='recover-closed-audit-and-project-actual-model',case=name,completed=len(results),new_native_model_calls=0));os.replace(pending,M/'progress.json')
 assert not errors and _source_snapshot(A,q['actor_commit'])==before and file_record(oldO/'result.json')==stable;write(O/'receipt.json',dict(execution='completed',cases=results,original_audit_results_reused=True,original_failure_retained=True,no_original_execution_reclassified=True,source_unchanged=True,new_native_model_calls=0,recognition_pending=True,scientific_verdict=None));raw=file_record(O/'receipt.json');write(M/'terminal.json',dict(execution='completed',cases=6,all_full_primary_audits_passed=True,actual_DATA_models=6,output=str(O),receipt=raw,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_verdict=None))
except BaseException as e:write(M/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),original_results_retained=True,new_native_model_calls=0));raise
finally:
 stop.set()
 if thread:thread.join(15)
 if vol:volume.release(vol['token'],note='Closed receipt/DATA recovery; original native results and original failure retained.')
 pool.release(lease['token'],note='Closed immutable six-model recovery; no native model recalculation.')
''';ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');old=json.loads((T/'timelearner-cold-mode-matrix-controls-fr1392/request.json').read_bytes());q=dict(kind='timelearner_closed_audit_receipt_recovery_and_DATA_projection',schema_version=1,job_id=j,unit='timelearner-'+j,actor=old['actor'],actor_commit=old['actor_commit'],worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),expected_cases=[x['name']for x in old['cases']],new_native_model_calls=0);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('11','/home/user/timelearner-refactor',j,D,memory=10*1024**3,wall=11000))
