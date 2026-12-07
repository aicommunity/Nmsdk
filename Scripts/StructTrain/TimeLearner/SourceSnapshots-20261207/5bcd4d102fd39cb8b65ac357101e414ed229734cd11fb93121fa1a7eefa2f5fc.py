from pathlib import Path
import sys,os,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
all_cases=json.loads((R/'Docs/StructTrain/TimeLearner/RetainedFast3GalleryDeclaration-20261203.json').read_bytes())['cases'];selected=list(all_cases);assert len(selected)==4 and all(r['state']=='rendered_awaiting_cache_publication'for r in selected)
job='m40-fast3-retained4-cache-publication-20261203';D=T/(job+'-controls');assert not D.exists();D.mkdir();B='/media/user/Data/TimeLearnerRefactor';data='/mnt/disk2tb/Nmsdk-StructTrainExpData';q=dict(kind='timelearner_core12_closed_gallery_publication',schema_version=1,job_id=job,unit='timelearner-'+job,base=B,actor=B+'/operators/split-output-archive-55405cc0632a-20261202-r2',actor_commit='55405cc0632a9158b67646716aba51eafe2717a5',data_root=data,memory_bytes=2*1024**3,controller_disk_bytes=4*1024**2,maximum_per_model_bytes=256*1024**2,minimum_base_free_bytes=8*1024**3,minimum_data_free_bytes=32*1024**3,cases=[dict(case_id=r['case_id'],source_job=r['request']['job_id'],source_cache=r['actual_readback']['terminal.json']['output'],source_owner=r['actual_readback']['owner.json'],expected_observations=r['request']['expected_observations'],source_invocation_id=r['dispatch']['state'].split('InvocationID=')[1].strip(),destination=data+'/cache/timelearner/RetainedFast3-'+r['case_id']+'-SomaLT-20261203')for r in selected],new_Native_calls=0)
worker=r'''from pathlib import Path
import os,sys,json,subprocess,traceback,shutil,time,threading
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A));assert not O.exists();O.mkdir()
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.report_cache import publish
from Scripts.StructTrain.TimeLearner.external_archive import store_data2,resolve
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'Data2-gallery-volume-20261201.sqlite3');lease=vl=thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
def write(n,v):return write_json_record(O/n,v,output_root=O)['file']
def require(v,r):
 if not v:raise ValueError(r)
def guard():
 require(not errors and not(C/'cancel.request').exists()and time.monotonic()-begun<1800,'gen4_publication_cancel_or_wall_limit')
 require(shutil.disk_usage(B).free>=q['minimum_base_free_bytes'] and shutil.disk_usage(q['data_root']).free>=q['minimum_data_free_bytes'],'gen4_publication_disk_floor')
def monitor():
 while not stop.wait(10):
  try:guard();pool.heartbeat(lease['token'],ttl_seconds=300);volume.heartbeat(vl['token'],ttl_seconds=300)
  except BaseException as e:
   errors.append(repr(e));import _thread;_thread.interrupt_main();return
try:
 write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 sources=[];destinations=[]
 for row in q['cases']:
  S=B/'readbacks'/row['source_job'];cache=Path(row['source_cache']);st=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show','timelearner-'+row['source_job'],'-p','MainPID','-p','InvocationID'],text=True).splitlines());require(st['MainPID']=='0'and st['InvocationID']in('',row['source_invocation_id']),'gen4_source_unit_not_closed')
  owner=row['source_owner'];proc=Path('/proc')/str(owner['pid']);require(not proc.exists()or(proc/'stat').read_text().rsplit(') ',1)[1].split()[19]!=owner['start_ticks'],'gen4_source_identity_live')
  t=json.loads((S/'terminal.json').read_bytes());require(not(S/'failure.json').exists()and t['execution']=='completed'and t['observations']==row['expected_observations'] and t['output']==str(cache),'gen4_source_incomplete');sources+=[S,cache];destinations.append(Path(row['destination']))
 require(shutil.disk_usage(B).free>=q['minimum_base_free_bytes']+q['controller_disk_bytes'],'gen4_metadata_admission');guard();before=_source_snapshot(A,q['actor_commit'])
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(O,'write'),*[(p,'read')for p in sources]]],demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['controller_disk_bytes']),ttl_seconds=300)
 vl=volume.reserve(q['job_id'],[dict(path=str(p),access='write')for p in destinations],demands=dict(disk_bytes=q['maximum_per_model_bytes']*len(destinations)),ttl_seconds=300);write('reservations.json',dict(main=lease,volume=vl));thread=threading.Thread(target=monitor,daemon=True);thread.start();results=[]
 for row in q['cases']:
  guard();cache=Path(row['source_cache']);destination=Path(row['destination']);entries=[p.relative_to(cache).as_posix()for folder in('restored/prepared','soma','lt_potential')for p in(cache/folder).rglob('*')if p.is_file()];indexes=['soma/index.html','lt_potential/index.html'];require(len(entries)==len(set(entries))and all((cache/n).is_file()for n in indexes),'gen4_source_file_closure')
  receipt=publish(cache,destination,Path(q['data_root']),entries=entries,indexes=indexes,maximum_bytes=q['maximum_per_model_bytes']);ref=store_data2(destination/'cache.json',Path(q['data_root']));resolve(ref,data_root=Path(q['data_root']));result=dict(case_id=row['case_id'],source_terminal=file_record(B/'readbacks'/row['source_job']/'terminal.json'),cache_manifest=receipt,cache_manifest_object=ref,destination=str(destination),visually_reviewed=False,figure_sets=2*row['expected_observations'],new_Native_calls=0);write(row['case_id'].lower()+'.json',result);results.append(result)
 require(_source_snapshot(A,q['actor_commit'])==before,'gen4_publication_actor_changed');guard();write('terminal.json',dict(execution='completed',validity='valid',cases=results,models=2,state_packages=len(results),logical_figure_sets=2*sum(c['expected_observations']for c in q['cases']),visually_reviewed=False,new_Native_calls=0,scientific_verdict=None))
except BaseException as e:write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:
 stop.set()
 if thread is not None:thread.join(timeout=12)
 if vl is not None:volume.release(vl['token'],note='twelve closed derived report caches published')
 if lease is not None:pool.release(lease['token'],note='twelve closed derived report caches published')
''';ast.parse(worker);(D/'worker.py').write_text(worker,'utf8');q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');root_record=R/'Docs/StructTrain/TimeLearner/RetainedFast3GalleryDeclaration-20261203.json';declaration=json.loads(root_record.read_bytes());declaration['cache_publication']=dict(state='declared_not_started',request=q);root_record.write_text(json.dumps(declaration,ensure_ascii=False,indent=2)+'\n','utf8');launch=control_dispatch('17',B,job,D,memory=q['memory_bytes'],wall=1800,transport_timeout=55,cpu_quota_percent=100);declaration['cache_publication'].update(state='dispatched',dispatch=launch);root_record.write_text(json.dumps(declaration,ensure_ascii=False,indent=2)+'\n','utf8');(T/'tl-fast3-retained4-cache-publication-dispatch-20261203.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8');print(json.dumps(launch))
