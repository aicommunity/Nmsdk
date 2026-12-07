from pathlib import Path
import sys,os,ast,json,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
inputs=json.loads((T/'tl-Ns48-figure-recovery-bindings-20261202.json').read_bytes());job='Jump12-ClassicNs16-SomaLT-figure-recovery-20261202';D=T/(job+'-controls');D.mkdir()
worker='''from pathlib import Path
import sys,os,json,time,traceback,shutil,threading,signal
sys.dont_write_bytecode=True
request=Path(sys.argv[1]).resolve(strict=True);C=request.parent;q=json.loads(request.read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests

def require(v,why):
 if not v:raise ValueError(why)
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write(chr(10))
require(C==B/'requests'/q['job_id']and not O.exists(),'Ns16_figures_owned_fresh_output');O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None;finished=threading.Event();watcher=None;start=time.monotonic();errors=[]
def guard():
 require(not errors,'Ns16_figures_watchdog:'+repr(errors));require(not(C/'cancel.request').exists()and time.monotonic()-start<q['maximum_wall_seconds'],'Ns16_figures_cancel_or_wall');require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=q['maximum_output_bytes'],'Ns16_figures_disk');pool.heartbeat(lease['token'],ttl_seconds=1200)
def watch():
 while not finished.wait(5):
  try:guard()
  except BaseException as e:
   errors.append(repr(e));write(O/'watchdog-failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));os.kill(os.getpid(),signal.SIGTERM);return
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'Ns16_figures_worker_changed');require(shutil.disk_usage(B).free>=32*1024**3+q['maximum_output_bytes'],'Ns16_figures_initial_disk')
 resources=coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(O,'write'),(C,'read'),(A,'read'),(Path(q['inputs']['terminal.json']['path']).parent,'read')]])
 lease=pool.reserve(q['job_id'],resources,demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_output_bytes']),ttl_seconds=1200);write(O/'reservation.json',lease);before=_source_snapshot(A,q['actor_commit']);watcher=threading.Thread(target=watch,daemon=True);watcher.start()
 for record in q['inputs'].values():require(file_record(Path(record['path']))==record,'Ns16_figures_input_changed')
 original=Path(q['inputs']['terminal.json']['path']).parent;terminal=load(q['inputs']['terminal.json']['path']);require(terminal['validity']=='valid_data_analysis'and terminal['members_verified']==1454 and terminal['complete_observations']==48 and terminal['new_Native_calls']==0,'Ns16_figures_independent_reader_required')
 spec=load(q['inputs']['figure-sources.json']['path']);require(len(spec['trials'])==16,'Ns16_figures_exact_sixteen_required');observations=O/'observations';observations.mkdir();mapping=[]
 for row in spec['trials']:
  old=row['id'];new=old.replace('_','-');require(new!=old and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-'for c in new),'Ns16_figures_declared_id_adapter');reference=row['observation'];source=original/reference['path'];require(file_record(source)['sha256']==reference['sha256']and file_record(source)['size']==reference['bytes'],'Ns16_figures_observation_changed');target=observations/(new+'.json');shutil.copyfile(source,target);require(file_record(target)['sha256']==reference['sha256'],'Ns16_figures_copy_changed');row['id']=new;row['case_id']=row['case_id'].replace('_','-');row['observation']={**reference,'path':target.relative_to(O).as_posix()};mapping.append(dict(source_id=old,figure_id=new))
 require(len({r['id']for r in spec['trials']})==16,'Ns16_figures_id_collision');thresholds={k.replace('_','-'):v for k,v in load(q['inputs']['decision-thresholds.json']['path']).items()};require(len(thresholds)==2,'Ns16_figures_threshold_mapping');write(O/'sources.json',spec);write(O/'thresholds.json',thresholds);write(O/'id-adapter.json',dict(kind='figure_filename_adapter_only',rows=mapping,old_files_unchanged=True,classification_changed=False))
 os.environ['MPLCONFIGDIR']=str(O/'mpl-config');os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
 from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
 charts={}
 for source in ['soma','lt_potential']:
  output=O/('figures-'+source);v=render(O/'sources.json',output,channel_source=source,decision_thresholds=thresholds if source=='lt_potential'else None);require(len(v['figures'])==16,'Ns16_figures_incomplete_render');charts[source]=dict(figures=16,manifest=file_record(output/'manifest.json'),visually_reviewed=False);guard()
 require(_source_snapshot(A,q['actor_commit'])==before,'Ns16_figures_actor_changed')
 for record in q['inputs'].values():require(file_record(Path(record['path']))==record,'Ns16_figures_final_source_changed')
 write(O/'terminal.json',dict(execution='completed',validity='valid_derived_figures',independent_reader_terminal=q['inputs']['terminal.json'],sources=file_record(O/'sources.json'),id_adapter=file_record(O/'id-adapter.json'),figures=charts,all16_patterns_per_channel_source=True,all_pages_visually_reviewed=False,external_report_cache_publication_pending=True,old_failed_figure_attempt_retained=True,new_Native_calls=0,new_Train=False,new_threshold_selection=False,classification_changed=False,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_retry=False));raise
finally:
 finished.set()
 if watcher is not None:watcher.join(timeout=10)
 if lease is not None:pool.release(lease['token'],note='Figure-only recovery closed; no Native or external child process started; inputs retained')
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q=dict(kind='timelearner_Classic_Ns_pair16_figure_only_recovery',schema_version=1,base='/home/user/Nmsdk-experiments',job_id=job,unit='timelearner-'+job,actor='/home/user/Nmsdk-experiments/operators/runtime-transition-policy-adadefa6c125-20261202',actor_commit='adadefa6c12528aa49e271435c392a5db3d4ede6',memory_bytes=3*1024**3,maximum_output_bytes=512*1024**2,maximum_wall_seconds=7200,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),inputs=inputs,new_Native_calls=0,new_Train=False,old_failed_attempt_retained=True)
(D/'request.json').write_text(json.dumps(q,indent=2),'utf8');v=dict(request=q,launch=control_dispatch('12',q['base'],job,D,memory=q['memory_bytes'],wall=7800));(T/'tl-ClassicNs16-figure-recovery-dispatch-20261202.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(dict(job_id=job,launch=v['launch'],Native_calls=0,source_observations=16)))
