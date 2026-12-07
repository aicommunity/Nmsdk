from pathlib import Path
import os,sys,json,shutil,time,threading,traceback,gc
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,D,AR=map(Path,[q['base'],q['actor'],q['data'],q['archive']])
O=B/'readbacks'/q['job_id'];P=O/'report';cache=D/'cache/timelearner'/q['job_id']
assert not O.exists() and not cache.exists();O.mkdir()
log=(O/'reader.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
sys.path[:0]=[str(A),q['plotting_site']]
os.environ.update(NMSDK_STRUCTTRAIN_ARCHIVE_ROOT=str(AR),MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
pool=disk=lease=dl=thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
 if not value:raise ValueError(reason)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'inhibition_gallery_worker_changed')
 require(_data_root(D)==D,'inhibition_gallery_data_changed')
 require(shutil.disk_usage(B).free>=36*1024**3 and shutil.disk_usage(D).free>=34*1024**3,'inhibition_gallery_disk_admission')
 before=_source_snapshot(A,q['actor_commit']);write(O/'plotting-runtime.json',plotting_runtime())
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(AR,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=4*1024**3))
 dl=disk.reserve(q['job_id'],[dict(path=str(p),access='write')for p in(cache,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=2*1024**3))
 write(O/'reservations.json',dict(main=lease,shared=dl));write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  require(not errors and time.monotonic()-begun<18000 and not(C/'cancel.request').exists(),'inhibition_gallery_cancel_wall_or_monitor')
  require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=4*1024**3,'inhibition_gallery_local_output_limit')
  require(shutil.disk_usage(D).free>=32*1024**3 and(not cache.exists()or _allocated_output_bytes(cache)<=1800*1024**2),'inhibition_gallery_cache_limit')
  pool.heartbeat(lease['token'],ttl_seconds=1200);disk.heartbeat(dl['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:
    errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start()
 plan=dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[])
 expected={};thresholds={};catalogues=[];restored_count=0;original_outcomes={}
 for spec in q['catalogues']:
  path=Path(spec['record']['path']);require(file_record(path)==spec['record'],'inhibition_catalogue_changed');cat=load(path);case=spec['case_id'];require(cat['kind']=='timelearner_closed_Linux_recognition_complete_primary'and cat['case_id']==case and cat['members']==spec['members'],'nine_Linux_primary_scope')
  packet=O/(case+'-package');packet.mkdir();bundle_ref=cat['objects']['bundle.json'];primary_ref=cat['objects']['primary.tar.xz']
  for name in('bundle.json','primary.tar.xz'):
   ref=cat['objects'][name];shutil.copyfile(resolve(ref,AR,data_root=D),packet/name);rec=file_record(packet/name);require((rec['size'],rec['sha256'])==(ref['bytes'],ref['sha256']),'nine_Linux_local_packet_changed')
  restored=O/(case+'-restored');restoration=restore_native_bundle(packet/'bundle.json',restored,compatibility='retain-regular-glog-aliases-v1');write(O/(case+'-restoration.json'),restoration);restored_count+=cat['members'];guard();t=cat['actual_terminal'];require(t['execution']=='completed'and t['all_owned_Native_groups_closed'],'nine_Linux_source_closed');original_outcomes[case]=t['source_training_outcome']
  for phase,key in [('baseline','baseline')]+([('confirmation','confirmation')]if t['confirmation']else[])+[('frozen-test','Test')]:
   source=t[key];require(source['complete_observations']==8 and source['frozen_model_verified'],'nine_Linux_complete_phase');identity=(case+'-'+phase).replace('_','-').lower();prefix=cat.get('phase_native_prefixes',{}).get(key,'recognition/'+phase+'/native');require((restored/prefix).is_dir(),'nine_Linux_native_member_prefix');expected[identity]=source;thresholds[identity]=source['effective_threshold']
   topology='Classic'if case.startswith('Classic-')else'Branch';norm='Ns'if'-Ns-'in case else'Rs';profile='Preinh 2,5'if'-Preinh2_5-'in case else'Gen';mode='NextSeg'if case.endswith('next_segment')else'SegEI'if case.endswith('segment_ei')else'NextSeg + SegEI'if case.endswith('both')else'без торможения'
   title=topology+' · '+norm+' · '+profile+' · '+mode+' · '+phase+' · Same-Matrix; остановленное обучение'
   plan['cases'].append(dict(id=identity,scale_group=identity,title_mode='pattern',context_title=title,native_directory=str(restored/prefix),bundle=file_record(packet/'bundle.json'),primary=primary_ref,primary_member_prefix=prefix,source_catalog=dict(relative_path=path.relative_to(AR).as_posix(),bytes=spec['record']['size'],sha256=spec['record']['sha256'])))
  catalogues.append(dict(record=spec['record'],bundle=bundle_ref,primary=primary_ref));guard()
 require(restored_count==q['expected_members']and len(plan['cases'])==q['expected_phases'],'nine_Linux_exact_primary_and_phases')
 write(O/'gallery-plan.json',plan);P.mkdir();prepared=prepare(O/'gallery-plan.json',P/'prepared')
 require(prepared['observations']==q['expected_observations']and len(prepared['cases'])==q['expected_phases'],'inhibition_all40_observations')
 for row in prepared['cases']:
  source=expected[row['id']];require(all(row['counts'].get(k)==v for k,v in source['counts'].items()) and row['model_revision']==source['model_revision'] and row['frozen_model_verified'],'inhibition_independent_metrics_or_model_differ:'+row['id'])
 write(O/'independent-reader.json',dict(execution='completed',validity='valid',source_catalogues=catalogues,cases=prepared['cases'],complete_observations=q['expected_observations'],new_Native_calls=0,original_Train_status=original_outcomes,source_runtime_not_reattested=True,scientific_verdict=None));gc.collect();guard()
 for channel in('soma','lt_potential'):
  write(O/'progress.pending.json',dict(phase='render-'+channel,observations=q['expected_observations']));os.replace(O/'progress.pending.json',O/'progress.json')
  result=render(P/'prepared/sources.json',P/channel,matplotlib_libs=q['plotting_site'],channel_source=channel,decision_thresholds=thresholds if channel=='lt_potential'else None)
  require(len(result['figures'])==q['expected_observations'],'inhibition_figure_inventory:'+channel);gc.collect();guard()
 (P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><title>Branch: число синапсов, без торможения</title><h1>Branch · Ns · Gen · торможение выключено</h1><p>Все24 реальные реакции:8 baseline,8 подтверждений порога и8 отдельного frozen Test. Historical Same-Matrix; полное окно2с, сброс перед каждой пробой. Test:1 TP,3 FP,0 FN,4 TN; целевой выход252,5мс предшествует последнему импульсу480мс. Исходный Train остаётся InvalidObservation. Исходные отказы двух попыток сохранены; готовые baseline и confirmation не повторялись. Показаны все участки сомы, фактический LT-потенциал, входные импульсы, порог и события.</p><a href="soma/index.html">Участки сомы</a><a href="lt_potential/index.html">Сигнал решения LT</a></html>','utf8')
 write(P/'summary.json',dict(cases=prepared['cases'],observations=q['expected_observations'],figure_sets=q['expected_figure_sets'],new_Native_calls=0,visual_review_complete=False,scientific_verdict=None));shutil.copytree(P,cache)
 sources={p.relative_to(P).as_posix():file_record(p)for p in P.rglob('*')if p.is_file()};previous=stable=None
 for attempt in range(6):
  guard()
  try:
   require(set(sources)=={p.relative_to(cache).as_posix()for p in cache.rglob('*')if p.is_file()},'inhibition_cache_namespace_changed');actual={n:file_record(cache/n)for n in sources};require(all((actual[n]['size'],actual[n]['sha256'])==(r['size'],r['sha256'])for n,r in sources.items()),'inhibition_cache_bytes_changed')
   if actual==previous:stable=actual;break
   previous=actual
  except RuntimeError as e:
   require(str(e).startswith('file changed during provenance capture: '+str(cache)),'inhibition_non_settling_failure:'+repr(e));previous=None
  time.sleep(2)
 require(stable is not None,'inhibition_two_complete_stable_cache_reads');write(O/'cache-files.json',dict(files=stable));write(O/'cache-readback.json',dict(files=len(stable),bytes=sum(r['size']for r in stable.values()),two_complete_stable_readbacks=True))
 require(_source_snapshot(A,q['actor_commit'])==before,'inhibition_gallery_actor_changed')
 for spec in q['catalogues']:require(file_record(Path(spec['record']['path']))==spec['record'],'inhibition_gallery_catalogue_changed')
 files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json'}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 create_native_bundle(files,O/'metadata-primary',dictionary_bytes=8*1024**2,deduplicate_content=True)
 objects={n:store_data2(O/'metadata-primary'/n,D)for n in('bundle.json','primary.tar.xz')}
 catalogue=dict(kind='timelearner_nine_Linux_recognition_independent_gallery',schema_version=1,objects=objects,cases=prepared['cases'],source_catalogues=catalogues,restored_members=q['expected_members'],complete_observations=q['expected_observations'],figure_sets=q['expected_figure_sets'],cache=str(cache),cache_files=len(stable),two_complete_stable_cache_readbacks=True,visual_review_complete=False,new_Native_calls=0,original_Train_outcome=original_outcomes,scientific_verdict=None)
 write(O/'catalogue.json',catalogue);ref=store_data2(O/'catalogue.json',D)
 for obj in [ref,*objects.values()]:resolve(obj,data_root=D)
 guard();write(O/'terminal.json',dict(execution='completed',validity='valid',catalogue=ref,objects=objects,restored_members=q['expected_members'],complete_observations=q['expected_observations'],figure_sets=q['expected_figure_sets'],cache=str(cache),cache_files=len(stable),visual_review_complete=False,new_Native_calls=0,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
finally:
 stop.set()
 if thread is not None:thread.join(timeout=15)
 if dl is not None:disk.release(dl['token'],note='closed40 independent reader and figures ended; no Native')
 if lease is not None:pool.release(lease['token'],note='closed40 independent reader and figures ended; no Native')
