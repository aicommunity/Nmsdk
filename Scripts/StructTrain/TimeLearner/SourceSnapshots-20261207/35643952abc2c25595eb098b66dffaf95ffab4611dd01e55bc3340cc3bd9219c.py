from pathlib import Path
import sys,os,json,hashlib,subprocess,time,threading,traceback,shutil,importlib.util
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,resolve
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.native_runtime_archive',C/'runtime-archive.py');adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
B=Path(q['base']);D=Path(q['data']);AR=Path(q['archive']);W=Path(q['workspace']);S=Path(q['source']);R=Path(q['resources']);RT=Path(q['runtime']);O=B/'readbacks'/q['job_id'];assert not O.exists()and not W.exists()and not RT.exists();O.mkdir();W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;leases=[];stop=threading.Event();errors=[];started=time.monotonic()
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
 assert not errors and not(C/'cancel.request').exists()and time.monotonic()-started<1800
 assert shutil.disk_usage(B).free>=q['minimum_home_free_bytes']and _allocated_output_bytes(O)<=q['maximum_metadata_bytes']and (_allocated_output_bytes(RT)if RT.exists()else 0)<=q['maximum_runtime_bytes']
 assert shutil.disk_usage(D).free>=32*1024**3 and _allocated_output_bytes(W)<=q['maximum_shared_bytes']
 for pool,lease in leases:pool.heartbeat(lease['token'],ttl_seconds=1200)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(repr(e));return
try:
 _data_root(D);assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'runtime-archive.py')['sha256']==q['adapter_sha256'];before=_source_snapshot(Path(q['actor']),q['actor_commit'])
 assert shutil.disk_usage(B).free>=q['minimum_home_free_bytes']+q['maximum_runtime_bytes']+q['maximum_metadata_bytes']
 main=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(q['data_registry']);reads=[dict(path=str(p),access='read')for p in(C,Path(q['actor']),AR)]
 for row in q['export']['projections']:reads.append(dict(path=str(Path(row['projection']['path']).parent),access='read'))
 reads=[dict(path=p,access=a)for p,a in sorted({(x['path'],x['access'])for x in reads})]
 lease=main.reserve(q['job_id'],coalesce_resource_requests(reads+[dict(path=str(O),access='write'),dict(path=str(RT),access='write')]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=q['maximum_runtime_bytes']+q['maximum_metadata_bytes']));leases.append((main,lease));dl=disk.reserve(q['job_id'],[dict(path=str(W),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_shared_bytes']));leases.append((disk,dl));write('reservations.json',dict(main=lease,shared=dl));thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
 archive_path=resolve(q['export']['runtime_archive'],AR);archive=json.loads(archive_path.read_bytes());restored=[]
 for row in q['export']['projections']:
  meta=Path(row['projection']['path']);pack=Path(row['pack']['path']);assert file_record(meta)==row['projection']and file_record(pack)==row['pack'];projection=json.loads(meta.read_bytes());target=S/row['relative_path']if row['role']=='compiled'else R;result=restore_repository(target,projection,meta.parent);restored.append(dict(role=row['role'],relative_path=row['relative_path'],result=result));guard()
 assert source_closure(S)==q['export']['source_closure']
 negatives={}
 for name,reason,kwargs in [('missing_console','runtime_deployment_executable_selection',dict(executables=('Test_PulseLib_StorageComponents',),resource_root=R)),('wrong_resource_tree','runtime_deployment_resource_source_changed',dict(executables=('NeuroModelerConsole',),resource_root=S/'Bin'))]:
  bad=RT.parent/(RT.name+'-negative-'+name);assert not bad.exists()
  try:adapter.deploy_variant(archive,'candidate',S,bad,AR,**kwargs)
  except ValueError as e:assert str(e)==reason,(name,str(e));negatives[name]=str(e)
  else:raise AssertionError('invalid native deployment admitted:'+name)
  assert not bad.exists()
 deployed=adapter.deploy_variant(archive,'candidate',S,RT,AR,executables=('NeuroModelerConsole',),resource_root=R);assert set(deployed)=={'NeuroModelerConsole'};runtime=deployed['NeuroModelerConsole'];verify_runtime(runtime);assert runtime['executable']['sha256']==archive['manifests']['candidate/NeuroModelerConsole']['original']['executable']['sha256'];runtime_record=write('Console-runtime.json',runtime)['file'];guard();assert _source_snapshot(Path(q['actor']),q['actor_commit'])==before
 write('terminal.json',dict(execution='completed',source_restored=restored,source_closure=source_closure(S),actual_resource_source=adapter.resource_source(R),runtime=runtime_record,original_Console_bytes_preserved=True,local_runtime_bytes=_allocated_output_bytes(RT),negative_controls=negatives,native_process_admission_pending=True,new_compilation=False,new_Native_calls=0,scientific_verdict=None))
except BaseException as e:write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:
 stop.set()
 if 'thread'in locals():thread.join(timeout=15)
 for pool,lease in reversed(leases):pool.release(lease['token'],note='Console/source portability preparation closed; no Native')
