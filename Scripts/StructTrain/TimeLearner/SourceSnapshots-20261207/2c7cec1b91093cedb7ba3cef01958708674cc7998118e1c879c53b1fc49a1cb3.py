from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,AR,W=map(Path,[q[k]for k in('base','actor','archive_root','workspace')]);O=B/'readbacks'/q['job_id'];assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
main=home=lease=hl=thread=None;stop=threading.Event();errors=[];started=time.monotonic()
def req(v,r):
 if not v:raise ValueError(r)
def load(p):return json.loads(Path(p).read_bytes())
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
 req(not errors and time.monotonic()-started<1200,'Rs3_archive_wall_or_watchdog')
 req(shutil.disk_usage(AR).free>=8*1024**3 and shutil.disk_usage(W).free>=24*1024**3,'Rs3_archive_floor')
 req(_allocated_output_bytes(W)<=4*1024**3 and _allocated_output_bytes(O)<=8*1024**2,'Rs3_archive_output_bound')
 if lease:main.heartbeat(lease['token'],ttl_seconds=1200)
 if hl:home.heartbeat(hl['token'],ttl_seconds=1200)
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'Rs3_archive_worker_changed');before=_source_snapshot(A,q['actor_commit'])
 marker=load('/mnt/disk2tb/Nmsdk-StructTrainExpData/data.root.json');req(marker['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3','Rs3_archive_Data2_identity')
 req(shutil.disk_usage(AR).free>=8*1024**3+128*1024**2 and shutil.disk_usage(W).free>=28*1024**3,'Rs3_archive_initial_admission')
 main=Reservations.open_existing(B/'resource-reservations.sqlite3');home=Reservations.open_existing(B/'resource-reservations-cadence-os.sqlite3');roots=[Path(c['source_root'])for c in q['cases']]
 resources=[dict(path=str(p),access=a)for p,a in[(C,'read'),(A,'read'),(O,'write'),(AR,'write')]+[(p,'read')for p in roots]]
 lease=main.reserve(q['job_id'],coalesce_resource_requests(resources),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=160*1024**2))
 hl=home.reserve(q['job_id'],[dict(path=str(W),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=4*1024**3))
 write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def watch():
  while not stop.wait(15):
   try:guard()
   except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
 materialized=[]
 for legacy in q['legacy_named_catalogues_to_materialize']:
  pp=AR/legacy['relative_path'];actual=file_record(pp);req(actual['size']==legacy['bytes']and actual['sha256']==legacy['sha256'],'Rs3_archive_legacy_named_catalogue_changed');reference=store(pp,AR);resolve(reference,AR);materialized.append(dict(named=actual,catalogue=reference))
 dep=load(resolve(q['SDK_dependency_catalogue'],AR));depbundle=load(resolve(dep['bundle'],AR));depids={(v['bytes'],v['sha256'])for v in depbundle['members'].values()};files={};records=[];cases=[]
 for prior in q['preserved_archive_attempts']:
  pc=B/'requests'/prior['job_id'];req(subprocess.check_output(['git','-C',str(pc),'rev-parse','HEAD'],text=True).strip()==prior['control_commit'],'Rs3_archive_prior_control_changed');state=subprocess.check_output(['systemctl','--user','show','tl-'+prior['job_id']+'.service','-p','MainPID'],text=True);req('MainPID=0\n'in state,'Rs3_archive_prior_controller_live')
  for role in('requests','readbacks'):
   for pp in (B/role/prior['job_id']).glob('*'):
    if pp.is_file()and not pp.is_symlink():files['earlier/'+prior['job_id']+'/'+role+'/'+pp.name]=pp
  bp=W/(prior['job_id']+'-control.bundle');subprocess.run(['git','-C',str(pc),'bundle','create',str(bp),'HEAD'],check=True,capture_output=True);files['earlier/'+prior['job_id']+'/control.bundle']=bp
 for index,source in enumerate(q['cases']):
  root=Path(source['source_root']);req(root.resolve(strict=True)==root and not root.is_symlink(),'Rs3_archive_original_root_alias');closure=inspect(root/'process/contained');req(closure['all_processes_closed'],'Rs3_archive_original_Native_live')
  actual={p.relative_to(root).as_posix():p for p in root.rglob('*')if p.is_file()or p.is_symlink()};req(not any(p.is_symlink()for p in actual.values())and len(actual)==source['files'],'Rs3_archive_original_member_scope')
  size=sum(p.stat().st_size for p in actual.values());req(size==source['bytes'],'Rs3_archive_original_size_changed')
  execution=load(root/'native/execution.json');req(all(execution[k]==v for k,v in source['execution'].items()),'Rs3_archive_original_training_state_changed')
  rt=load(root/'process/runtime.json');req(rt['runtime_fingerprint']==q['expected_runtime_fingerprint']and rt['source_closure']==q['expected_source_closure'],'Rs3_archive_runtime_or_source_closure_changed')
  loaded=load(root/'process/loaded-files.json');req(len(loaded)==28 and all((v['size'],v['sha256'])in depids for v in loaded),'Rs3_archive_original_runtime_bytes_missing_from_dependency')
  for n,p in sorted(actual.items()):
   rec=file_record(p);name='cases/'+source['case_id']+'/'+n;files[name]=p;records.append(dict(member=name,source_path=str(p),record=rec))
  cases.append(dict(case_id=source['case_id'],source_job=source['source_job'],source_root=str(root),source_files=len(actual),source_bytes=size,training_outcome=execution['training_outcome'],completed_boundary=execution['completed_boundary'],model_revision=execution['model_revision'],native_execution_counts=execution['native_execution_counts'],runtime_fingerprint=rt['runtime_fingerprint'],source_closure=rt['source_closure'],loaded_files=loaded,all_original_loaded_bytes_available_in_shared_SDK=True,original_Native_closure=closure,old_kernel_observation_not_recreated=True))
  write('progress-case-'+str(index)+'.json',dict(phase='original_source_inventory_complete',case_id=source['case_id'],files=len(actual),bytes=size));guard()
 req(sum(c['source_bytes']for c in cases)<=2*1024**3,'Rs3_archive_source_total_bound')
 bp=W/'producer-control.bundle';subprocess.run(['git','-C',str(C),'bundle','create',str(bp),'HEAD'],check=True,capture_output=True);files.update({'control/request.json':C/'request.json','control/worker.py':C/'worker.py','control/source.bundle':bp})
 inv=dict(kind='timelearner_original_Rs3_full_Train_inventory',schema_version=1,cases=cases,source_records=records,SDK_dependency_catalogue=q['SDK_dependency_catalogue'],new_Native_calls=0,new_scientific_Train=False,source_files_not_deleted=True,legacy_named_catalogue_refs_materialized=materialized,prior_archive_attempts=q['preserved_archive_attempts'],outer_administrative_controller_cgroup_reattested=False)
 p=W/'original-inventory.json';p.write_bytes((json.dumps(inv,ensure_ascii=False,indent=2)+'\n').encode());files['original-inventory.json']=p
 write('packing-started.json',dict(source_members=len(files),source_bytes=sum(v.stat().st_size for v in files.values()),maximum_compressed_bytes=128*1024**2))
 bundle=create_native_bundle(files,W/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True);guard();compressed=(W/'primary/primary.tar.xz').stat().st_size;req(compressed<=128*1024**2,'Rs3_archive_compressed_bound')
 restoration=restore_native_bundle(W/'primary/bundle.json',W/'restored',compatibility=RETAIN_ALIASES);req(restoration['archive_members_verified']==len(bundle['members']),'Rs3_archive_local_restore_failed');guard()
 for row in records:req(file_record(Path(row['source_path']))==row['record'],'Rs3_archive_original_changed_during_publication')
 objects={n:store(W/'primary'/n,AR)for n in('bundle.json','primary.tar.xz')}
 catalogue=dict(kind='timelearner_original_BASE12_Rs3_complete_Train_primary',schema_version=1,bundle=objects['bundle.json'],primary=objects['primary.tar.xz'],members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],compressed_bytes=compressed,original_source_files=len(records),original_source_bytes=sum(c['source_bytes']for c in cases),cases=cases,SDK_dependency_catalogue=q['SDK_dependency_catalogue'],local_restore_verified=True,all_original_sources_rehashed_after_pack=True,all_actual_loaded_bytes_bound_to_shared_SDK=True,independent_full_primary_reader_pending=True,legacy_named_catalogue_refs_materialized=materialized,prior_archive_attempts=q['preserved_archive_attempts'],source_files_deleted=False,new_Native_calls=0,new_scientific_Train=False,whole_plan_complete=False)
 write('catalogue.json',catalogue);ref=store(O/'catalogue.json',AR);resolve(ref,AR);named=AR/q['catalogue_relative_path'];named.parent.mkdir(parents=True,exist_ok=True);write_json_record(named,catalogue,output_root=AR);req(file_record(named)['sha256']==ref['sha256'],'Rs3_archive_named_publication_mismatch')
 req(_source_snapshot(A,q['actor_commit'])==before,'Rs3_archive_actor_changed');guard()
 write('terminal.json',dict(execution='completed',validity='all_original_three_Rs_Train_source_files_archived_and_restored',catalogue=ref,named_catalogue=file_record(named),members=len(bundle['members']),original_source_files=len(records),compressed_bytes=compressed,independent_full_primary_reader_pending=True,new_Native_calls=0,new_scientific_Train=False,whole_plan_complete=False))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 stop.set()
 if thread:thread.join(timeout=17)
 if hl:home.release(hl['token'],note='Original Rs3 Train primary archive OS workspace ended.')
 if lease:main.release(lease['token'],note='Original Rs3 Train primary archive publication ended; no model execution.')
