from pathlib import Path
import os,sys,json,shutil,hashlib,time,threading,traceback,html,gc
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,D,AR=map(Path,[q['base'],q['actor'],q['data'],q['archive']]);O=B/'readbacks'/q['job_id'];P=O/'report';cache=D/'cache/timelearner'/q['job_id']
assert not O.exists()and not cache.exists();O.mkdir();log=(O/'reader.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
sys.path[:0]=[str(A),q['plotting_site']];os.environ.update(NMSDK_STRUCTTRAIN_ARCHIVE_ROOT=str(AR),MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
pool=disk=lease=dl=None;stop=threading.Event();errors=[];thread=None;begun=time.monotonic()

def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
 if not value:raise ValueError(reason)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)

try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'pair48_worker_changed')
 require(_data_root(D)==D,'pair48_Data2_changed');catalogue_path=Path(q['catalogue']['path']);require(file_record(catalogue_path)==q['catalogue'],'pair48_catalogue_changed')
 cat=load(catalogue_path);require(cat['kind']=='timelearner_closed_windows_recognition_full_primary'and cat['members']==3895 and len(cat['source_cases'])==2,'pair48_exact_source_population')
 cat['bundle']=cat['objects']['bundle.json'];cat['primary']=cat['objects']['primary.tar.xz'];families=[]
 for row in cat['source_cases']:
  role=row['profile_id'];phases=[]
  for phase,key in(('baseline','baseline'),('confirmation','confirmation'),('frozen-test','Test')):
   source=row[key];require(source['execution']=='completed'and source['frozen_model_verified']and source['native_groups_closed'],'source_closed48_phase_not_valid')
   phases.append(dict(phase=phase,native_member_prefix='recognition-pair/'+role+'-'+key+'/native',counts=source['counts'],threshold=source['effective_threshold'],model_revision=source['model_revision']))
  families.append(dict(profile_id=role,source_training_outcome=row['source_training_outcome'],complete_observations=24,phases=phases))
 cat['cases']=families;write(O/'catalogue-adapter.json',dict(kind='closed_Windows_profile_pair_to_gallery_cases',schema_version=1,source=q['catalogue'],adapter_does_not_change_models_observations_or_statuses=True,cases=families,new_Native_calls=0))
 require(shutil.disk_usage(B).free>=36*1024**3 and shutil.disk_usage(D).free>=34*1024**3,'pair48_disk_admission')
 before=_source_snapshot(A,q['actor_commit']);write(O/'plotting-runtime.json',plotting_runtime())
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(AR,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=4*1024**3))
 dl=disk.reserve(q['job_id'],[dict(path=str(p),access='write')for p in(cache,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=2*1024**3))
 write(O/'reservations.json',dict(main=lease,shared=dl));write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  require(not errors and time.monotonic()-begun<18000 and not(C/'cancel.request').exists(),'pair48_cancel_wall_or_monitor')
  require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=4*1024**3,'pair48_local_disk_or_output_bound')
  require(shutil.disk_usage(D).free>=32*1024**3 and(not cache.exists()or _allocated_output_bytes(cache)<=1800*1024**2),'pair48_shared_cache_bound')
  pool.heartbeat(lease['token'],ttl_seconds=1200);disk.heartbeat(dl['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start()
 packet=O/'package';packet.mkdir();shutil.copyfile(resolve(cat['bundle'],AR,data_root=D),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',cat['primary'])
 restoration=restore_native_bundle(packet/'bundle.json',O/'restored',compatibility='retain-regular-glog-aliases-v1');write(O/'restoration.json',restoration);guard()
 plan=dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[]);expected={};thresholds={}
 for family in cat['cases']:
  require(family['source_training_outcome']in('budget_exhausted','invalid_observation')and family['complete_observations']==24,'pair48_original_training_status_changed')
  for phase in family['phases']:
   pid=family['profile_id'];identity=(pid+'-'+phase['phase']).replace('_','-');prefix=phase['native_member_prefix']
   expected[identity]=phase;thresholds[identity]=phase['threshold']
   title='Branch · Ns · '+('AsymRm, C = 1 нФ'if pid=='asymrm_c1nf'else'TauH0, C = 0,25 нФ')+' · '+phase['phase']+' · Same-Matrix; '+('бюджет поиска исчерпан'if family['source_training_outcome']=='budget_exhausted'else'невалидное наблюдение при обучении')
   plan['cases'].append(dict(id=identity,scale_group=identity,title_mode='pattern',context_title=title,native_directory=str(O/'restored'/prefix),bundle=file_record(packet/'bundle.json'),primary=cat['primary'],primary_member_prefix=prefix,source_catalog=dict(relative_path=catalogue_path.relative_to(AR).as_posix(),bytes=q['catalogue']['size'],sha256=q['catalogue']['sha256'])))
 require(len(plan['cases'])==6,'pair48_exact_six_phases');write(O/'gallery-plan.json',plan);P.mkdir();prepared=prepare(O/'gallery-plan.json',P/'prepared')
 require(prepared['observations']==48 and len(prepared['cases'])==6,'pair48_full_observations_required')
 for row in prepared['cases']:
  source=expected[row['id']];require(all(row['counts'].get(k)==v for k,v in source['counts'].items())and row['model_revision']==source['model_revision']and row['frozen_model_verified'],'pair48_metrics_or_model_differ:'+row['id'])
 write(O/'independent-reader.json',dict(execution='completed',validity='valid',source_catalogue=q['catalogue'],cases=prepared['cases'],complete_observations=48,new_Native_calls=0,original_Train_status={r['profile_id']:r['source_training_outcome']for r in cat['cases']},profile_and_capacity_change_together=True,single_capacity_causality_claimed=False,source_runtime_not_reattested=True,scientific_verdict=None));gc.collect();guard()
 views={}
 for channel in('soma','lt_potential'):
  write(O/'progress.pending.json',dict(phase='render-'+channel,observations=48));os.replace(O/'progress.pending.json',O/'progress.json')
  result=render(P/'prepared/sources.json',P/channel,matplotlib_libs=q['plotting_site'],channel_source=channel,decision_thresholds=thresholds if channel=='lt_potential'else None)
  require(len(result['figures'])==48,'pair48_figure_inventory:'+channel);views[channel]=file_record(P/channel/'manifest.json');gc.collect();guard()
 (P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><title>Branch Ns: AsymRm и TauH0</title><style>body{margin:24px;font:18px system-ui}a{display:block;margin:20px}</style><h1>Branch/Ns: два физических профиля</h1><p>Все48 наблюдений: baseline, подтверждение порога и frozen Test. Train AsymRm invalid_observation; TauH0 budget_exhausted; Same-Matrix. Профиль и ёмкость меняются одновременно: результат не выделяет причинный эффект одной C. Сигнал решения LT и участки сомы показаны отдельно, с действительными входами и событиями выхода. Полные и увеличенные виды сохраняют масштаб для визуального анализа.</p><a href="soma/index.html">Участки сомы и входные импульсы: все48 реакций</a><a href="lt_potential/index.html">Потенциал LT, реальный порог и события: все48 реакций</a></html>','utf8')
 write(P/'summary.json',dict(cases=prepared['cases'],observations=48,figure_sets=96,new_Native_calls=0,visual_review_complete=False,scientific_verdict=None));shutil.copytree(P,cache)
 sources={p.relative_to(P).as_posix():file_record(p)for p in P.rglob('*')if p.is_file()};previous=None;stable=None
 for attempt in range(6):
  guard()
  try:
   require(set(sources)=={p.relative_to(cache).as_posix()for p in cache.rglob('*')if p.is_file()},'pair48_cache_namespace_changed');actual={n:file_record(cache/n)for n in sources};require(all((actual[n]['size'],actual[n]['sha256'])==(r['size'],r['sha256'])for n,r in sources.items()),'pair48_cache_bytes_changed')
   if actual==previous:stable=actual;break
   previous=actual
  except RuntimeError as e:
   require(str(e).startswith('file changed during provenance capture: '+str(cache)),'pair48_non_settling_failure:'+repr(e));previous=None
  time.sleep(2)
 require(stable is not None,'pair48_two_stable_cache_reads_required');write(O/'cache-files.json',dict(files=stable));write(O/'cache-readback.json',dict(files=len(stable),bytes=sum(r['size']for r in stable.values()),two_complete_stable_readbacks=True))
 require(_source_snapshot(A,q['actor_commit'])==before and file_record(catalogue_path)==q['catalogue'],'pair48_actor_or_catalogue_changed')
 files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json'}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 bundle=create_native_bundle(files,O/'metadata-primary',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store_data2(O/'metadata-primary'/n,D)for n in('bundle.json','primary.tar.xz')}
 catalogue=dict(kind='timelearner_Branch_Ns_Cpair_independent48_gallery96',schema_version=1,objects=objects,cases=prepared['cases'],source_catalogue=q['catalogue'],restored_members=cat['members'],complete_observations=48,figure_sets=96,cache=str(cache),cache_files=len(stable),two_complete_stable_cache_readbacks=True,visual_review_complete=False,new_Native_calls=0,original_Train_outcome={r['profile_id']:r['source_training_outcome']for r in cat['cases']},scientific_verdict=None)
 write(O/'catalogue.json',catalogue);ref=store_data2(O/'catalogue.json',D)
 for obj in [ref,*objects.values()]:resolve(obj,data_root=D)
 guard();write(O/'terminal.json',dict(execution='completed',validity='valid',catalogue=ref,objects=objects,restored_members=cat['members'],complete_observations=48,figure_sets=96,cache=str(cache),cache_files=len(stable),visual_review_complete=False,new_Native_calls=0,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
finally:
 stop.set()
 if thread is not None:thread.join(timeout=15)
 if dl is not None:disk.release(dl['token'],note='Branch Ns closed48 independent read/gallery ended; no Native')
 if lease is not None:pool.release(lease['token'],note='Branch Ns closed48 independent read/gallery ended; no Native')
