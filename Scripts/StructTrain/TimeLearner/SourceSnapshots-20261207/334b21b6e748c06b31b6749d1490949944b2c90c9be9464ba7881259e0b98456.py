from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
source=json.loads((T/'tl-geometry8-exact-source-20261202.json').read_bytes())
job='Elder-ClassicNs-geometry8-full-audit-DATA-20261202';D=T/(job+'-controls');D.mkdir()
worker='''from pathlib import Path
import sys,os,json,time,traceback,threading,shutil,gc,_thread
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);S=Path(q['source']);N=S/'native';data=Path(q['data_root']);D=data/'analysis/timelearner'/q['job_id'];sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2
def require(v,why):
 if not v:raise ValueError(why)
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
require(C==B/'requests'/q['job_id']and not O.exists()and not D.exists(),'geometry_audit_fresh_owned_scope');O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
log=(O/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=dl=None;dp=None;done=threading.Event();errors=[];thread=None;started=time.monotonic()
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(N/'execution.json')==q['execution_record'],'geometry_audit_frozen_source')
 before=_source_snapshot(A,q['actor_commit']);require(_data_root(data)==data and S.is_relative_to(data/'experiments/timelearner'),'geometry_audit_source_DATA2_identity')
 require(inspect(S/'process/contained')['all_processes_closed']and load(S/'process/result.json')['all_processes_closed'],'geometry_audit_source_group_live')
 require(shutil.disk_usage(B).free>=2*1024**3+q['maximum_local_output_bytes']and shutil.disk_usage(data).free>=64*1024**3+q['maximum_data_bytes'],'geometry_audit_disk_admission')
 require(int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024>=q['memory_bytes']+3*1024**3,'geometry_audit_memory_admission')
 lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'read'),(S,'read'),(O,'write')]]),demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_output_bytes']),ttl_seconds=1200);write(O/'reservation.json',lease)
 dp=Reservations(B/'resource-reservations-geometry-audit-data2.sqlite3',capacity=dict(disk_bytes=q['maximum_data_bytes']),disk_root=data)
 dl=dp.reserve(q['job_id'],[dict(path=str(D),access='write'),dict(path=str(data/'archive'),access='write')],demands=dict(disk_bytes=q['maximum_data_bytes']),ttl_seconds=1200);write(O/'data-reservation.json',dl)
 D.mkdir(parents=True)
 def guard():
  require(not(C/'cancel.request').exists()and not errors and time.monotonic()-started<q['maximum_wall_seconds'],'geometry_audit_cancel_or_timeout')
  require(shutil.disk_usage(B).free>=2*1024**3 and shutil.disk_usage(data).free>=64*1024**3 and _allocated_output_bytes(O)<=q['maximum_local_output_bytes']and _allocated_output_bytes(D)<=q['maximum_data_bytes'],'geometry_audit_output_bound');pool.heartbeat(lease['token'],ttl_seconds=1200);dp.heartbeat(dl['token'],ttl_seconds=1200)
 def watch():
  while not done.wait(5):
   try:guard()
   except BaseException as e:errors.append(repr(e));_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();write(O/'progress.json',dict(phase='full-production-audit-403-trials',new_Train=False))
 require(file_record(Path(q['package']['path']))==q['package'],'geometry_audit_model_file_changed')
 audit=audit_execution('train',N,load(N/'job.json'));write(O/'full-primary-audit.json',audit);require(audit['training_outcome']=='budget_exhausted','geometry_audit_outcome_changed');del audit;gc.collect()
 receipt=project_file(Path(q['package']['path']),D/'model-data.json',expected_bytes=q['package']['size'],expected_sha256=q['package']['sha256'],maximum_source_bytes=1024**3,maximum_output_bytes=128*1024**2)
 write(O/'projection-receipt.json',receipt);gc.collect();data_model=load(D/'model-data.json');parameters=data_model['parameters'];revision=data_model['model_revision'];require(revision==q['model_revision'],'geometry_audit_projection_revision_changed');del data_model;gc.collect()
 reference=store_data2(D/'model-data.json',data)
 require(file_record(N/'execution.json')==q['execution_record']and file_record(Path(q['package']['path']))==q['package']and _source_snapshot(A,q['actor_commit'])==before and inspect(S/'process/contained')['all_processes_closed'],'geometry_audit_final_source_changed');guard()
 write(O/'terminal.json',dict(execution='completed',validity='full_primary_audited_and_physical_DATA_projected',full_primary_audit=file_record(O/'full-primary-audit.json'),projection_receipt=file_record(O/'projection-receipt.json'),model_DATA=reference,actual_model_revision=revision,actual_parameters=parameters,source_training_outcome='budget_exhausted',source_original_bytes_retained=True,new_Train=False,native_import_pending=True,recognition_and_calibration_pending=True,primary_archival_pending=True,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),monitor_errors=errors,new_Train=False,no_automatic_Train_retry=True));raise
finally:
 done.set()
 if thread is not None:thread.join(timeout=10)
 if dl is not None:dp.release(dl['token'],note='Owned DATA projection writer stopped; original 403-trial source retained.')
 if lease is not None:pool.release(lease['token'],note='Full source audit/projection stopped; no Native or new Train launched.')
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q=dict(kind='timelearner_closed_geometry_primary_audit_and_DATA_projection',schema_version=1,base='/home/user/timelearner-refactor',job_id=job,unit='timelearner-'+job,actor='/home/user/timelearner-refactor/operators/generated-json-197819aee79e-20261201',actor_commit='197819aee79ee153cdc8bc8c30cd8ce62ef6c8d5',source=source['source'],execution_record=source['execution_record'],package=source['package'],model_revision=source['execution']['model_revision'],data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',memory_bytes=16*1024**3,maximum_local_output_bytes=16*1024**2,maximum_data_bytes=256*1024**2,maximum_wall_seconds=10800,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),new_Train=False)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
v=dict(request=q,launch=control_dispatch('11',q['base'],job,D,memory=q['memory_bytes'],wall=11000))
(T/'tl-Elder-geometry8-full-audit-dispatch-20261202.json').write_text(json.dumps(v,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=v['launch'],source_trials=403,package_bytes=q['package']['size'],new_Train=False)))
