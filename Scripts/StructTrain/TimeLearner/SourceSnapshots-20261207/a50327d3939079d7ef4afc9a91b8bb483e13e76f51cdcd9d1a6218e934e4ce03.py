from pathlib import Path
import sys,os,ast,json,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
inputs=json.loads((T/'tl-Ns48-cache-admission-inputs-20261202.json').read_bytes());job='Jump12-ClassicNs16-SomaLT-DATA2-cache-20261202';D=T/(job+'-controls');D.mkdir()
worker='''from pathlib import Path
import sys,os,json,time,traceback,shutil,threading,signal
sys.dont_write_bytecode=True
request=Path(sys.argv[1]).resolve(strict=True);C=request.parent;q=json.loads(request.read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);source=Path(q['source_terminal']['path']).parent;data=Path(q['data_root']);destination=data/'cache/timelearner'/q['cache_name'];sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.report_cache import collect,publish
from Scripts.StructTrain.TimeLearner.external_archive import store_data2

def require(v,why):
 if not v:raise ValueError(why)
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write(chr(10))
require(C==B/'requests'/q['job_id']and not O.exists()and not destination.exists(),'Ns_cache_owned_fresh_output');O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');lease=vl=None;finished=threading.Event();watcher=None;start=time.monotonic();errors=[]
def guard():
 require(not errors,'Ns_cache_watchdog:'+repr(errors));require(not(C/'cancel.request').exists()and time.monotonic()-start<q['maximum_wall_seconds'],'Ns_cache_cancel_or_wall');require(shutil.disk_usage(B).free>=32*1024**3 and shutil.disk_usage(data).free>=32*1024**3 and _allocated_output_bytes(O)<=q['maximum_metadata_bytes']and _allocated_output_bytes(destination)<=q['maximum_cache_bytes'],'Ns_cache_disk_or_output');pool.heartbeat(lease['token'],ttl_seconds=1200);volume.heartbeat(vl['token'],ttl_seconds=1200)
def watch():
 while not finished.wait(5):
  try:guard()
  except BaseException as e:
   errors.append(repr(e));write(O/'watchdog-failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));os.kill(os.getpid(),signal.SIGTERM);return
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(Path(q['source_terminal']['path']))==q['source_terminal'],'Ns_cache_inputs_changed')
 require(load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3','Ns_cache_DATA_identity')
 require(shutil.disk_usage(B).free>=32*1024**3+q['maximum_metadata_bytes']and shutil.disk_usage(data).free>=32*1024**3+q['maximum_cache_bytes'],'Ns_cache_initial_disk')
 resources=coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(O,'write'),(C,'read'),(A,'read'),(source,'read')]])
 lease=pool.reserve(q['job_id'],resources,demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_metadata_bytes']),ttl_seconds=1200)
 vl=volume.reserve(q['job_id']+'-cache',[dict(path=str(destination),access='write'),dict(path=str(data/'objects'),access='write')],demands=dict(disk_bytes=q['maximum_cache_bytes']),ttl_seconds=1200);write(O/'reservation.json',dict(host=lease,data=vl));before=_source_snapshot(A,q['actor_commit']);watcher=threading.Thread(target=watch,daemon=True);watcher.start()
 terminal=load(q['source_terminal']['path']);require(terminal['execution']=='completed'and terminal['validity']=='valid_derived_figures'and terminal['all16_patterns_per_channel_source']and terminal['new_Native_calls']==0,'Ns_cache_complete_figures_required')
 entries=['sources.json','thresholds.json','id-adapter.json','terminal.json'];entries.extend(p.relative_to(source).as_posix()for folder in ['observations','figures-soma','figures-lt_potential']for p in (source/folder).rglob('*')if p.is_file());indexes=['figures-soma/index.html','figures-lt_potential/index.html']
 plan=collect(source,entries,indexes);write(O/'cache-plan.json',dict(files=len(plan['files']),bytes=sum(r['size']for r in plan['files'].values()),indexes=indexes))
 result=publish(source,destination,data,entries=entries,indexes=indexes,maximum_bytes=q['maximum_cache_bytes']);write(O/'publication.json',result);reference=store_data2(destination/'cache.json',data_root=data);guard()
 require(file_record(Path(q['source_terminal']['path']))==q['source_terminal']and _source_snapshot(A,q['actor_commit'])==before,'Ns_cache_final_source_changed')
 write(O/'terminal.json',dict(execution='completed',validity='valid_derived_report_cache',cache=str(destination),cache_manifest=file_record(destination/'cache.json'),cache_reference=reference,publication=file_record(O/'publication.json'),source_terminal=q['source_terminal'],figures_visually_reviewed=False,all16_patterns_per_channel_source=True,new_Native_calls=0,new_Train=False,source_files_unchanged=True,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_retry=False));raise
finally:
 finished.set()
 if watcher is not None:watcher.join(timeout=10)
 if vl is not None:volume.release(vl['token'],note='Only this Python publisher closed; cache retained')
 if lease is not None:pool.release(lease['token'],note='Derived DATA2 report publication closed; no Native started')
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q=dict(kind='timelearner_Classic_Ns16_derived_report_cache_publication',schema_version=1,base='/home/user/Nmsdk-experiments',job_id=job,unit='timelearner-'+job,actor='/home/user/Nmsdk-experiments/operators/runtime-transition-policy-adadefa6c125-20261202',actor_commit='adadefa6c12528aa49e271435c392a5db3d4ede6',data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',cache_name='ClassicNsPair48-ScientificFigures-20261202-r2',source_terminal=inputs['terminal'],memory_bytes=1024**3,maximum_metadata_bytes=16*1024**2,maximum_cache_bytes=512*1024**2,maximum_wall_seconds=7200,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),new_Native_calls=0)
(D/'request.json').write_text(json.dumps(q,indent=2),'utf8');v=dict(request=q,launch=control_dispatch('12',q['base'],job,D,memory=q['memory_bytes'],wall=7800));(T/'tl-ClassicNs16-cache-publication-dispatch-20261202.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(dict(job_id=job,launch=v['launch'],cache_name=q['cache_name'],Native_calls=0)))
