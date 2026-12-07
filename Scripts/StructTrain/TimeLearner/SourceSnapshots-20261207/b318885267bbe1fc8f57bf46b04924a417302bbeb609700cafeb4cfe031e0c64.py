from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='M40-ClassicNs32-SomaLT-report-cache-20261202';D=T/(job+'-controls');assert not D.exists();D.mkdir()
source=json.loads((T/'tl-M40-Ns32-local-gallery-dispatch-20261202-r3.json').read_bytes())
q=dict(kind='timelearner_closed_gallery_publication',schema_version=1,base='/media/user/Data/TimeLearnerRefactor',job_id=job,unit='timelearner-'+job,
    actor='/media/user/Data/TimeLearnerRefactor/operators/split-output-archive-55405cc0632a-20261202-r2',actor_commit='55405cc0632a9158b67646716aba51eafe2717a5',
    source_job=source['request']['job_id'],source_invocation_id='a9aa9bed38414effba6965f2845452a2',
    source_cache=source['request']['output_root']+'/'+source['request']['job_id'],
    destination='/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/ClassicNs32-SomaLT-20261202',
    data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',maximum_bytes=4*1024**3,memory_bytes=4*1024**3,maximum_wait_seconds=18000,new_Native_calls=0)
worker="""from pathlib import Path
import os,sys,json,time,subprocess,hashlib,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.report_cache import publish
from Scripts.StructTrain.TimeLearner.external_archive import store_data2,resolve
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False)
def require(v,r):
 if not v:raise ValueError(r)
require(not O.exists()and hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'],'gallery_publish_fresh_code');O.mkdir();lease=vl=None
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'Data2-gallery-volume-20261201.sqlite3');start=time.monotonic();S=B/'readbacks'/q['source_job'];cache=Path(q['source_cache'])
write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit'],executable=str(Path(sys.executable).resolve(strict=True))))
try:
 while True:
  require(time.monotonic()-start<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'gallery_publish_wait_or_cancel')
  st=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show','timelearner-'+q['source_job'],'-p','MainPID','-p','InvocationID'],text=True).splitlines())
  require(st['InvocationID']in('',q['source_invocation_id']),'gallery_publish_source_unit_reused')
  if st['MainPID']=='0'and pool.inspect()['reserved']['slots']==0:break
  time.sleep(5)
 require((S/'terminal.json').is_file()and not(S/'failure.json').exists(),'gallery_publish_source_not_complete')
 terminal=json.loads((S/'terminal.json').read_bytes());require(terminal['execution']=='completed'and terminal['observations']==256 and terminal['cache']==str(cache),'gallery_publish_complete256_required')
 before=_source_snapshot(A,q['actor_commit'])
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(S,'read'),(cache,'read'),(O,'write')]],demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=1024**2),ttl_seconds=1200)
 destination=Path(q['destination']);data=Path(q['data_root']);vl=volume.reserve(q['job_id'],[dict(path=str(destination),access='write')],demands=dict(disk_bytes=q['maximum_bytes']),ttl_seconds=1200)
 entries=[p.relative_to(cache).as_posix()for folder in ('prepared','soma-figures','LT-figures')for p in (cache/folder).rglob('*')if p.is_file()]
 indexes=['soma-figures/index.html','LT-figures/index.html']
 require(len(entries)==len(set(entries))and all((cache/n).is_file()for n in indexes),'gallery_publish_file_closure')
 receipt=publish(cache,destination,data,entries=entries,indexes=indexes,maximum_bytes=q['maximum_bytes'])
 ref=store_data2(destination/'cache.json',data);resolve(ref,data_root=data)
 require(_source_snapshot(A,q['actor_commit'])==before,'gallery_publish_actor_changed')
 write(O/'terminal.json',dict(execution='completed',source_terminal=file_record(S/'terminal.json'),cache_manifest=receipt,cache_manifest_object=ref,source_figure_count=dict(soma=terminal['soma_figures'],LT=terminal['LT_figures']),destination=str(destination),visually_reviewed=False,new_Native_calls=0,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:
 if vl is not None:volume.release(vl['token'],note='Full report closure copied and verified; only derived cache retained.')
 if lease is not None:pool.release(lease['token'],note='Report cache publication closed; no Native launched.')
"""
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8');q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('17',q['base'],job,D,memory=q['memory_bytes'],wall=27000,transport_timeout=55,cpu_quota_percent=100)
(T/'tl-M40-Ns32-gallery-publication-dispatch-20261202.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8');print(json.dumps(dict(job_id=job,launch=launch,new_Native_calls=0)))
