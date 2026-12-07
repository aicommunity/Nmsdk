from pathlib import Path
import os,sys,json,ast,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='M40-offload-closed-ClassicRs-fr1110-cache-20261203-r1';D=T/(job+'-controls');D.mkdir()
w=r'''from pathlib import Path
import os,sys,json,time,traceback,shutil,threading
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,S,D,T=map(Path,[q[k]for k in('base','actor','source','data','destination')]);O=B/'readbacks'/q['job_id'];O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
pool=disk=lease=dl=thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'cache_offload_worker_changed');before=_source_snapshot(A,q['actor_commit']);req(S==Path('/media/user/Data/Nmsdk-StructTrainExpArchive/cache/timelearner/Classic-Rs-gallery-recovery-fr1110')and S.resolve(strict=True)==S and S.is_dir(),'cache_offload_exact_source');req(_data_root(D)==D and T==D/'cache/timelearner/m40-offloaded-20261203/Classic-Rs-gallery-recovery-fr1110'and not T.exists(),'cache_offload_exact_destination');req(shutil.disk_usage(D).free>=34*1024**3,'cache_offload_data2_floor')
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'Data2-gallery-volume-20261201.sqlite3')
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(S,'write'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=32*1024**2));dl=disk.reserve(q['job_id'],[dict(path=str(p),access='write')for p in(T,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=2*1024**3))
 write('reservations.json',dict(main=lease,shared=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  req(not errors and time.monotonic()-begun<7200 and not(C/'cancel.request').exists(),'cache_offload_cancel_wall_or_monitor');req(shutil.disk_usage(D).free>=32*1024**3,'cache_offload_data_floor');pool.heartbeat(lease['token'],ttl_seconds=1200);disk.heartbeat(dl['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:
    errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();original={}
 for p in S.rglob('*'):
  req(not p.is_symlink(),'cache_offload_source_alias')
  if p.is_file():original[p.relative_to(S).as_posix()]=file_record(p)
 total=sum(v['size']for v in original.values());req(len(original)==14624 and total==1574901460 and total<2*1024**3,'cache_offload_fixed_population');write('source-inventory.json',dict(source=str(S),files=original,total_bytes=total));free_before=shutil.disk_usage(S).free
 T.mkdir(parents=True)
 for n,rec in original.items():
  dest=T/n;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(S/n,dest)
  req(file_record(S/n)==rec,'cache_offload_source_changed_during_copy:'+n)
 guard();last=None;stable=None
 for attempt in range(6):
  req({p.relative_to(T).as_posix()for p in T.rglob('*')if p.is_file()}==set(original),'cache_offload_destination_namespace')
  actual={n:file_record(T/n)for n in original};req(all((v['size'],v['sha256'])==(actual[n]['size'],actual[n]['sha256'])for n,v in original.items()),'cache_offload_destination_bytes')
  if actual==last:stable=actual;break
  last=actual;time.sleep(2);guard()
 req(stable is not None,'cache_offload_two_stable_reads');write('destination-inventory.json',dict(destination=str(T),files=stable,two_complete_stable_readbacks=True))
 req({p.relative_to(S).as_posix()for p in S.rglob('*')if p.is_file()}==set(original),'cache_offload_source_namespace_changed')
 for n,rec in original.items():req(file_record(S/n)==rec,'cache_offload_source_changed_before_retirement:'+n)
 req(S.resolve(strict=True)==S and S.parent==Path('/media/user/Data/Nmsdk-StructTrainExpArchive/cache/timelearner'),'cache_offload_final_delete_scope');req(_source_snapshot(A,q['actor_commit'])==before,'cache_offload_actor_changed')
 write('verified-before-retirement.json',dict(source=str(S),destination=str(T),files=len(original),bytes=total,source_inventory=file_record(O/'source-inventory.json'),destination_inventory=file_record(O/'destination-inventory.json'),two_complete_stable_reads=True,operation='retire only the byte-verified old derived cache after full Data2 copy; primary archive objects unchanged'))
 shutil.rmtree(S);S.mkdir()
 relocation=dict(kind='timelearner_derived_cache_relocation',schema_version=1,old_cache=str(S),new_cache=str(T),files=len(original),bytes=total,data_storage_id=q['data_storage_id'],source_primary_objects_changed=False,receipt=str(O/'verified-before-retirement.json'))
 with(S/'relocated-cache.json').open('x',encoding='utf8')as f:json.dump(relocation,f,indent=2);f.write('\n')
 (S/'index.html').write_text('<!doctype html><meta charset="utf-8"><h1>Кэш отчёта перенесён на disk2tb</h1><p>Все файлы сохранены и проверены побайтно. Новый каталог: '+str(T)+'</p><p>Windows: \\10.245.1.15\\E\\Nmsdk-StructTrainExpData\\cache\\timelearner\\m40-offloaded-20261203\\Classic-Rs-gallery-recovery-fr1110</p>','utf8')
 refs={n:store_data2(O/n,D)for n in('source-inventory.json','destination-inventory.json','verified-before-retirement.json')}
 for ref in refs.values():resolve(ref,data_root=D)
 write('terminal.json',dict(execution='completed',validity='valid_verified_cache_relocation',source=str(S),destination=str(T),files=len(original),bytes=total,metadata_objects=refs,two_complete_stable_readbacks=True,old_cache_retired_after_verification=True,old_path_contains_explicit_relocation_marker=True,free_bytes_before=free_before,free_bytes_after=shutil.disk_usage(S).free,primary_archive_objects_changed=False,new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_experiment_retry=True));raise
finally:
 stop.set()
 if thread is not None:thread.join(timeout=15)
 if dl is not None:disk.release(dl['token'],note='verified old cache moved to Data2')
 if lease is not None:pool.release(lease['token'],note='verified old cache moved to Data2')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w.encode())
q=dict(kind='timelearner_verified_closed_derived_cache_offload',schema_version=1,job_id=job,unit='tl-'+job,base='/media/user/Data/TimeLearnerRefactor',actor='/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203',actor_commit='a95ea782c641c5f39c886106b803f2b7fa33124d',source='/media/user/Data/Nmsdk-StructTrainExpArchive/cache/timelearner/Classic-Rs-gallery-recovery-fr1110',data='/mnt/disk2tb/Nmsdk-StructTrainExpData',destination='/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/m40-offloaded-20261203/Classic-Rs-gallery-recovery-fr1110',data_storage_id='53aa6baa-14da-4688-b16c-7bbd52b8dae3',worker_sha256=hashlib.sha256(w.encode()).hexdigest(),authorization='User authorized moving old data to disk2tb and removing confirmed duplicates/caches; all old cache bytes retained and checked twice before old copy is removed. No primary object or code is removed.',purpose='Recover Data4 headroom after physical_export_disk_admission; preserve successful baseline and existing8GiB floor.')
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('17',q['base'],job,D,memory=2*1024**3,wall=7800)
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
