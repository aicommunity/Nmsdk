from pathlib import Path
import os,sys,json,traceback,time,shutil,gc
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,D=map(Path,[q[k]for k in('base','actor','data_root')]);O=B/'readbacks'/q['job_id'];O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,resolve,store_data2
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
p=d=l=dl=None;begun=time.monotonic()
def require(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'independent_primary_reader_changed');_data_root(D);before=_source_snapshot(A,q['actor_commit']);I=D/'cache/verification/timelearner'/q['job_id'];require(not I.exists()and shutil.disk_usage(B).free>=1536*1024**2,'reader_fresh_paths_or_local_disk_floor')
 p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in[(A,'read'),(C,'read'),(O,'write')]],ttl_seconds=7200,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=8*1024**2));dl=d.reserve(q['job_id'],[dict(path=str(v),access='write')for v in(I,D/'archive')],ttl_seconds=7200,demands=dict(disk_bytes=2*1024**3));I.mkdir(parents=True)
 write('reservations.json',dict(main=l,data2=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 catalogue=json.loads(resolve(q['source_catalogue'],data_root=D).read_bytes());require(catalogue['members']==654 and catalogue['expanded_bytes']==519942470,'source_primary_catalogue_differs')
 for name,ref in catalogue['objects'].items():shutil.copyfile(resolve(ref,data_root=D),I/name)
 restored=restore_native_bundle(I/'bundle.json',I/'restored',compatibility='retain-regular-glog-aliases-v1');write('restoration.json',restored)
 R=I/'restored';require(sum(1 for f in R.rglob('*')if f.is_file())==654,'restored_namespace_incomplete');S=R/'source-train';job=json.loads((S/'train-job.json').read_bytes());actual=audit_execution('train',S/'train/native',job);original=json.loads((R/'independent-full-primary-reader/full-primary-audit.json').read_bytes());require(actual==original,'independent_complete_Train_audit_differs')
 physical=json.loads((S/'train/native/train_physical_model_data.json').read_bytes());pa=audit_physical_model_data(physical);require(pa['model_revision']==actual['training_audit']['model_revision']and actual['training_outcome']=='invalid_observation'and actual['completed_boundary']is False,'independent_source_model_or_outcome_changed');del physical;gc.collect()
 write('independent-reader.json',dict(execution='completed',validity='valid_complete_primary',source_catalogue=q['source_catalogue'],members_verified=654,expanded_bytes=519942470,full_production_Train_audit_matches=True,physical_audit=pa,original_JSON_failure_retained=(R/'source-controller/failure.json').is_file(),original_Native_kernel_not_reattested=True,new_Native_calls=0,new_Train=False,source_training_outcome=actual['training_outcome'],completed_boundary=False,recognition_complete=False,wall_seconds=time.monotonic()-begun,scientific_verdict=None))
 ref=store_data2(O/'independent-reader.json',D);require(_source_snapshot(A,q['actor_commit'])==before,'independent_reader_source_changed');write('terminal.json',dict(execution='completed',validity='valid',independent_reader=ref,source_catalogue=q['source_catalogue'],members_verified=654,full_production_Train_audit_matches=True,recognition_complete=False,new_Native_calls=0,source_files_deleted=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
finally:
 if dl is not None:d.release(dl['token'],note='Independent exact primary reader ended; archived sources retained')
 if l is not None:p.release(l['token'],note='Independent exact primary reader ended; no model calculation')
