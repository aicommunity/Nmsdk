from pathlib import Path
import sys,os,json,time,traceback,threading,shutil
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
B=Path(q['base']);D=Path(q['data']);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;leases=[];stop=threading.Event();errors=[];started=time.monotonic()
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
 assert not errors and not(C/'cancel.request').exists()and time.monotonic()-started<1800 and shutil.disk_usage(B).free>=q['minimum_home_free_bytes']and _allocated_output_bytes(O)<=32*1024**2 and shutil.disk_usage(D).free>=32*1024**3
 for pool,lease in leases:pool.heartbeat(lease['token'],ttl_seconds=1200)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(repr(e));return
try:
 _data_root(D);assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];before=_source_snapshot(Path(q['actor']),q['actor_commit']);assert shutil.disk_usage(B).free>=q['minimum_home_free_bytes']+32*1024**2
 reads=[dict(path=str(p),access='read')for p in(C,Path(q['actor']))]
 for value in q['sources'].values():reads.extend(dict(path=str(Path(row['projection']['path']).parent),access='read')for row in value['projections'])
 reads=[dict(path=p,access=a)for p,a in sorted({(x['path'],x['access'])for x in reads})];main=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(q['data_registry']);lease=main.reserve(q['job_id'],coalesce_resource_requests(reads+[dict(path=str(O),access='write')]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=32*1024**2));leases.append((main,lease));dl=disk.reserve(q['job_id'],[dict(path=str(D/'archive'),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_new_objects_bytes']));leases.append((disk,dl));write('reservations.json',dict(main=lease,objects=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
 catalog=dict(kind='timelearner_archived_native_SDK_source_projections',schema_version=1,SDKs={},source_packs_unchanged=True,source_workspace_required_after_publication=False,at_run_resource_bytes_retrospectively_attested=False,new_Native_calls=0,scientific_verdict=None);unique={};references=[]
 for name,value in q['sources'].items():
  rows=[]
  for row in value['projections']:
   meta=Path(row['projection']['path']);pack=Path(row['pack']['path']);assert file_record(meta)==row['projection']and file_record(pack)==row['pack'];entry={k:v for k,v in row.items()if k not in ('projection','pack')};entry['original_inventory_filename']=meta.name;entry['original_pack_filename']=pack.name
   for role,path in [('projection',meta),('pack',pack)]:
    unique.setdefault(file_record(path)['sha256'],file_record(path)['size']);assert sum(unique.values())<=q['maximum_new_objects_bytes'];ref=store_data2(path,D);assert file_record(resolve(ref,data_root=D))['sha256']==row[role]['sha256'];entry[role]=ref;references.append(ref);guard()
   assert file_record(meta)==row['projection']and file_record(pack)==row['pack'];rows.append(entry)
  catalog['SDKs'][name]=dict(runtime_archive=value['runtime_archive'],compiled_source_closure=value['source_closure'],source_projections=rows)
 record=write('catalogue.json',catalog)['file'];ref=store_data2(O/'catalogue.json',D);assert file_record(resolve(ref,data_root=D))['sha256']==record['sha256'];assert _source_snapshot(Path(q['actor']),q['actor_commit'])==before;guard()
 write('terminal.json',dict(execution='completed',catalogue=ref,SDKs=len(catalog['SDKs']),source_projections=sum(len(v['source_projections'])for v in catalog['SDKs'].values()),source_object_refs=len(references),unique_source_object_bytes=sum(unique.values()),source_pack_and_actor_bytes_unchanged=True,source_workspace_required_after_publication=False,at_run_resource_bytes_retrospectively_attested=False,new_Native_calls=0,new_compilation=False,scientific_verdict=None))
except BaseException as e:write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:
 stop.set()
 if 'thread'in locals():thread.join(timeout=15)
 for pool,lease in reversed(leases):pool.release(lease['token'],note='Existing source projection publication closed; no Native')
