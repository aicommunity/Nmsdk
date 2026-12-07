from pathlib import Path
import sys,os,json,time,traceback,threading,shutil,importlib.util
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,resolve
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.native_runtime_archive',C/'runtime-archive.py');adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
B=Path(q['base']);D=Path(q['data']);AR=Path(q['archive']);W=Path(q['workspace']);S=W/'compiled';R=W/'resources/Bin';O=B/'readbacks'/q['job_id'];assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;leases=[];stop=threading.Event();errors=[];started=time.monotonic()
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
 assert not errors and not(C/'cancel.request').exists()and time.monotonic()-started<1800
 assert shutil.disk_usage(B).free>=q['minimum_home_free_bytes']and _allocated_output_bytes(O)<=32*1024**2
 assert shutil.disk_usage(D).free>=32*1024**3 and _allocated_output_bytes(W)<=q['maximum_shared_bytes']
 for pool,lease in leases:pool.heartbeat(lease['token'],ttl_seconds=1200)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(repr(e));return
try:
 _data_root(D);assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'runtime-archive.py')['sha256']==q['adapter_sha256'];before=_source_snapshot(Path(q['actor']),q['actor_commit']);assert shutil.disk_usage(B).free>=q['minimum_home_free_bytes']+32*1024**2
 main=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(q['data_registry']);reads=[dict(path=str(p),access='read')for p in(C,Path(q['actor']),AR)];reads.extend(dict(path=str(Path(row['projection']['path']).parent),access='read')for row in q['export']['projections']);reads=[dict(path=p,access=a)for p,a in sorted({(x['path'],x['access'])for x in reads})]
 lease=main.reserve(q['job_id'],coalesce_resource_requests(reads+[dict(path=str(O),access='write')]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=32*1024**2));leases.append((main,lease));dl=disk.reserve(q['job_id'],[dict(path=str(W),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_shared_bytes']));leases.append((disk,dl));write('reservations.json',dict(main=lease,shared=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
 archive_path=resolve(q['export']['runtime_archive'],AR);archive=json.loads(archive_path.read_bytes());verified=[]
 for digest,row in archive['files'].items():
  path=resolve(row['object'],AR);record=file_record(path);assert record['sha256']==digest and record['size']==row['size'];verified.append(dict(sha256=digest,bytes=row['size'],roles=row['roles']));guard()
 restored=[]
 for row in q['export']['projections']:
  meta=Path(row['projection']['path']);pack=Path(row['pack']['path']);assert file_record(meta)==row['projection']and file_record(pack)==row['pack'];projection=json.loads(meta.read_bytes());target=S/row['relative_path']if row['role']=='compiled'else R;result=restore_repository(target,projection,meta.parent);restored.append(dict(role=row['role'],relative_path=row['relative_path'],commit=row['commit'],result=result));guard()
 assert source_closure(S)==q['export']['source_closure'];resources=adapter.resource_source(R);assert all(resources==entry['resource_source']for entry in archive['manifests'].values());assert _source_snapshot(Path(q['actor']),q['actor_commit'])==before;guard()
 write('terminal.json',dict(execution='completed',runtime_archive=q['export']['runtime_archive'],unique_runtime_bytes_verified=sum(row['bytes']for row in verified),runtime_objects_verified=verified,source_projections_restored=restored,source_closure=source_closure(S),actual_resource_source=dict(git_commit=resources['git_commit'],sha256=resources['sha256'],files=len(resources['files'])),source_and_actor_unchanged=True,local_runtime_materialized=False,relocated_runtime_admitted=False,new_compilation=False,new_Native_calls=0,scientific_verdict=None))
except BaseException as e:write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:
 stop.set()
 if 'thread'in locals():thread.join(timeout=15)
 for pool,lease in reversed(leases):pool.release(lease['token'],note='Independent current M40 SDK archive/source reader closed; no Native')
