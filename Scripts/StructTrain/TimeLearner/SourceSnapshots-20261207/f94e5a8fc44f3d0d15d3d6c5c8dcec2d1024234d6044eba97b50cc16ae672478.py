from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
pub=json.loads((T/'tl-ClassicRs-short16-cache-publication-current-20261203.json').read_bytes())
source=json.loads((T/'tl-ClassicRs-short16-source-closed-and-selected-20261203.json').read_bytes())
worker=r'''from pathlib import Path
import sys,os,json,subprocess,hashlib,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store_data2,resolve
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
def require(v,r):
 if not v:raise ValueError(r)
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False)
require(not O.exists()and file_record(C/'worker.py')['sha256']==q['worker_sha256'],'metadata_closeout_fresh_source')
O.mkdir();pool=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'Data2-gallery-volume-20261201.sqlite3');lease=vl=None
try:
 before=_source_snapshot(A,q['actor_commit'])
 for rec in q['closed_terminals']:
  p=Path(rec['path']);require(file_record(p)==rec and json.loads(p.read_bytes())['execution']=='completed','metadata_closeout_terminal_changed')
 for pid in q['closed_PIDs']:require(not Path('/proc/'+str(pid)).exists(),'metadata_closeout_source_live')
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(O,'write')]+[(Path(p),'read')for p in q['sources'].values()]],demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=16*1024**2),ttl_seconds=1200)
 data=Path(q['data_root']);vl=volume.reserve(q['job_id'],[dict(path=str(data/'archive'),'access'='write')],demands=dict(disk_bytes=16*1024**2),ttl_seconds=1200)
 files={};total=0
 for label,value in q['sources'].items():
  root=Path(value);require(root.is_dir(),'metadata_closeout_source_missing')
  for directory,children,names in os.walk(root,followlinks=False):
   children[:]=[n for n in children if n!='.git']
   for name in names:
    p=Path(directory)/name;require(not p.is_symlink(),'metadata_closeout_source_alias');total+=p.stat().st_size;files[label+'/'+p.relative_to(root).as_posix()]=p
 require(total<=4*1024**2,'metadata_closeout_byte_bound')
 for label,value in q['controls'].items():
  p=O/(label+'-controls.bundle');subprocess.run(['git','-C',value,'bundle','create',str(p),'HEAD'],check=True,capture_output=True,timeout=60);files['control-git/'+p.name]=p
 bundle=create_native_bundle(files,O/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True)
 objects={name:store_data2(O/'primary'/name,data)for name in('bundle.json','primary.tar.xz')}
 for ref in objects.values():resolve(ref,data_root=data)
 require(_source_snapshot(A,q['actor_commit'])==before,'metadata_closeout_actor_changed')
 catalogue=dict(kind='timelearner_closed_reader_gallery_metadata_primary',schema_version=1,source_primary=q['source_primary'],objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],source_controls_and_control_git_retained=True,initial_failed_bootstrap_retained=True,original_raw_primary_not_duplicated=True,new_Native_calls=0,scientific_verdict=None)
 write(O/'catalogue.json',catalogue);ref=store_data2(O/'catalogue.json',data)
 write(O/'terminal.json',dict(execution='completed',validity='bytes_and_closed_source_verified',catalogue=ref,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],new_Native_calls=0,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:
 if vl is not None:volume.release(vl['token'],note='Only immutable tiny metadata primary published; source cache untouched.')
 if lease is not None:pool.release(lease['token'],note='Closed reader/gallery metadata archived; no Native launched.')
'''
worker=worker.replace("dict(path=str(data/'archive'),'access'='write')","dict(path=str(data/'archive'),access='write')")
ast.parse(worker)
job='m40-classicrs-short16-closeout-metadata-20261203';D=T/(job+'-controls');assert not D.exists();D.mkdir();B='/media/user/Data/TimeLearnerRefactor';r1='m40-classicrs-short16-reader-gallery-20261203';r2=r1+'-r2';publication='m40-classicrs-short16-cache-publication-20261203'
q=dict(kind='timelearner_closed_reader_gallery_metadata_archive',schema_version=1,base=B,job_id=job,unit='timelearner-'+job,actor=B+'/operators/split-output-archive-55405cc0632a-20261202-r2',actor_commit='55405cc0632a9158b67646716aba51eafe2717a5',data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',source_primary=source['terminal.json']['catalogue'],closed_PIDs=[656137,675217],closed_terminals=[source['file_records']['terminal.json'],pub['terminal.json_record']],sources={'original-failed-controls':B+'/requests/'+r1,'accepted-reader-controls':B+'/requests/'+r2,'accepted-reader-readback':B+'/readbacks/'+r2,'cache-publication-controls':B+'/requests/'+publication,'cache-publication-readback':B+'/readbacks/'+publication},controls={'original-failed':B+'/requests/'+r1,'reader':B+'/requests/'+r2,'publication':B+'/requests/'+publication},new_Native_calls=0)
(D/'worker.py').write_text(worker,'utf8');q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
r=control_dispatch('17',B,job,D,memory=2*1024**3,wall=3600,transport_timeout=55,cpu_quota_percent=100)
(T/'tl-ClassicRs-short16-closeout-metadata-20261203-dispatch.json').write_text(json.dumps(dict(request=q,launch=r),indent=2)+'\n','utf8');print(json.dumps(r))
