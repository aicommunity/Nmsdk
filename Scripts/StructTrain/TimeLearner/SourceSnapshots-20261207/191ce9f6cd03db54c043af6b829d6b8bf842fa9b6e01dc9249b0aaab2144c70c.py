from pathlib import Path
import os,sys,json,time,traceback,subprocess,shutil,threading
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,D=map(Path,[q[k]for k in('base','actor','data_root')]);O=B/'readbacks'/q['job_id'];W=D/'workspaces/closed-timelearner-primary'/q['job_id'];assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
from Scripts.StructTrain.TimeLearner.closed_native_collection import verify_closed_namespace
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
p=d=l=dl=thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
 req(not errors and time.monotonic()-begun<7200 and not(C/'cancel.request').exists(),'available_primary_cancel_wall_monitor')
 req(shutil.disk_usage(B).free>=8*1024**3 and _allocated_output_bytes(O)<=32*1024**2,'available_primary_metadata_floor_or_bound')
 req(shutil.disk_usage(D).free>=32*1024**3 and _allocated_output_bytes(W)<=2*1024**3,'available_primary_shared_bound')
 if l:p.heartbeat(l['token'],ttl_seconds=1200)
 if dl:d.heartbeat(dl['token'],ttl_seconds=1200)
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'available_primary_worker_changed');_data_root(D)
 before=_source_snapshot(A,q['actor_commit']);roots={k:Path(v)for k,v in q['roots'].items()};SC=B/'requests'/q['source_job'];metadata=roots['source-controller']
 original=json.loads((metadata/'terminal.json').read_bytes());req(original['Native_execution']=='timeout' and original['runtime_provenance']=='incomplete_loaded_files' and original['all_Native_groups_closed'],'available_primary_original_failure_not_preserved')
 state=subprocess.check_output(['systemctl','--user','show','tl-'+q['source_job']+'.service','-p','MainPID','-p','ActiveState'],text=True);req('MainPID=0\n' in state and 'ActiveState=active\n'not in state,'available_primary_original_owner_live')
 closures=[]
 for root in roots.values():
  for path in root.rglob('owned-unit.json'):
   s=inspect(path.parent);req(s['all_processes_closed'],'available_primary_original_Native_live');closures.append(dict(path=str(path.parent),state=s))
 req(len(closures)==7,'available_primary_expected_7_owned_groups')
 req(all(file_record(Path(v['path']))==v for v in q['original_source_records'].values()),'available_primary_original_bound_bytes_changed')
 p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(q['data_registry'])
 l=p.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(v),access=a)for v,a in [(A,'read'),(C,'read'),(SC,'read'),(O,'write'),*((v,'read')for v in roots.values())]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=32*1024**2))
 dl=d.reserve(q['job_id'],[dict(path=str(v),access='write')for v in(W,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=4*1024**3))
 write('reservations.json',dict(main=l,data2=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 write('original-closure.json',dict(groups=closures,original_controller=state,all_source_groups_closed=True,original_execution=original,new_Train=False,scientific_verdict=None))
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();guard();files={};checks=[]
 for label,root in roots.items():
  snap=snapshot(root.parent,[root.name]);regular={n:dict(bytes=v['bytes'],sha256=v['sha256'])for n,v in snap['regular'][root.name].items()};links=snap['links'][root.name];declarations=[dict(root=str(root),relative_path=n,expected_bytes=v['bytes'],expected_sha256=v['sha256'])for n,v in regular.items()];verify_closed_namespace(root,declarations,links);checks.append((root,declarations,links))
  for name in regular:files[label+'/'+name]=root/name
  for name in links:
   target=(root/name).resolve(strict=True);req((root/name).name in ALIASES and target.is_relative_to(root)and target.is_file(),'available_primary_unsupported_alias');files[label+'/'+name]=target
  guard()
 for folder,dirs,names in os.walk(SC):
  dirs[:]=[n for n in dirs if n!='.git']
  for name in names:
   path=Path(folder)/name;req(not path.is_symlink(),'available_primary_control_alias');files['source-controls/'+path.relative_to(SC).as_posix()]=path
 control_commit=subprocess.check_output(['git','-C',str(SC),'rev-parse','HEAD'],text=True).strip();bundle_path=W/'original-controls.bundle';subprocess.run(['git','-C',str(SC),'bundle','create',str(bundle_path),'HEAD'],check=True,capture_output=True,timeout=60);files['Git-controls/original-controls.bundle']=bundle_path
 for name in ('request.json','worker.py','sdk-archive-reference.json'):files['producer/'+name]=C/name
 files['producer/original-closure.json']=O/'original-closure.json'
 total_source_bytes=sum(v.stat().st_size for v in files.values())
 req(total_source_bytes<=q['maximum_source_bytes'],'available_primary_source_byte_bound')
 write('source-byte-inventory.json',dict(files=len(files),expanded_source_bytes=total_source_bytes,maximum_source_bytes=q['maximum_source_bytes'],compressed_workspace_bound_bytes=2*1024**3,Data2_new_write_reservation_bytes=4*1024**3))
 body=create_native_bundle(files,W/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True)
 objects={name:store_data2(W/'primary'/name,D)for name in('bundle.json','primary.tar.xz')}
 for ref in objects.values():resolve(ref,data_root=D)
 for root,decl,links in checks:verify_closed_namespace(root,decl,links);guard()
 req(_source_snapshot(A,q['actor_commit'])==before,'available_primary_actor_changed')
 req(all(file_record(Path(v['path']))==v for v in q['original_source_records'].values()),'available_primary_source_records_changed')
 catalogue=dict(kind='timelearner_interrupted_ClassicNsFast3_complete_available_primary',schema_version=1,source_job=q['source_job'],source_control_commit=control_commit,objects=objects,members=len(body['members']),expanded_bytes=body['expanded_bytes'],source_records=q['original_source_records'],source_model_revision=q['model_revision'],original_Native_execution='timeout',original_Native_runtime_provenance='incomplete_loaded_files',original_training_outcome='budget_exhausted',observed_probes=434,full_final_training_history_audit_complete=False,all_available_files_retained=True,source_files_deleted=False,source_training_certificate_created=False,new_Native_calls=0,new_Train=False,independent_restoration_complete=False,scientific_verdict=None)
 write('catalogue.json',catalogue);ref=store_data2(O/'catalogue.json',D);resolve(ref,data_root=D);write('terminal.json',dict(execution='completed',validity='byte_and_closure_only_all_available_interrupted_source',catalogue=ref,members=len(body['members']),expanded_bytes=body['expanded_bytes'],original_failure_preserved=True,new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 stop.set()
 if thread:thread.join(timeout=12)
 if dl:d.release(dl['token'],note='All-available interrupted source byte publication ended; original statuses unchanged.')
 if l:p.release(l['token'],note='No new model/Train calls; original source groups were closed.')
