from pathlib import Path
import os,sys,json,shutil,time,threading,traceback,gc,hashlib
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
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,_root,store_data2,resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
pool=disk=pub=lease=dl=pl=thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
 if not value:raise ValueError(reason)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)
try:
 require(file_record(C/'producer.py')['sha256']==q['producer_sha256'],'L8_gallery_producer_changed')
 require(_data_root(D)==D and _root(AR)==AR,'L8_gallery_storage_identity')
 require(shutil.disk_usage(B).free>=36*1024**3 and shutil.disk_usage(D).free>=34*1024**3 and shutil.disk_usage(AR).free>=8*1024**3,'L8_gallery_disk_admission')
 before=_source_snapshot(A,q['actor_commit']);write(O/'plotting-runtime.json',plotting_runtime())
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');pub=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3')
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=4*1024**3))
 dl=disk.reserve(q['job_id'],[dict(path=str(p),access='write')for p in(cache,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=2*1024**3))
 named=AR/'experiments/2026-12-03/Jump12-L8-complete-available-primary-20261203.json'
 pl=pub.reserve(q['job_id'],[dict(path=str(named.parent),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=1024**2))
 write(O/'reservations.json',dict(main=lease,shared=dl,named_catalogue=pl));write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  require(not errors and time.monotonic()-begun<18000 and not(C/'cancel.request').exists(),'L8_gallery_cancel_wall_or_monitor')
  require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=4*1024**3,'L8_gallery_local_output_limit')
  require(shutil.disk_usage(D).free>=32*1024**3 and(not cache.exists()or _allocated_output_bytes(cache)<=1800*1024**2),'L8_gallery_cache_limit')
  pool.heartbeat(lease['token'],ttl_seconds=1200);disk.heartbeat(dl['token'],ttl_seconds=1200);pub.heartbeat(pl['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:
    errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start()
 catpath=resolve(q['source_catalogue'],data_root=D);raw=catpath.read_bytes();cat=json.loads(raw)
 require(cat['kind']=='timelearner_L8_complete_available_primary' and cat['source_failure_preserved'] and cat['actual_recognition_observations']==24,'L8_gallery_wrong_catalogue')
 named.parent.mkdir(parents=True,exist_ok=True)
 if not named.exists():
  with named.open('xb')as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
 previous_named=named_record=None
 for attempt in range(6):
  try:
   candidate=file_record(named);require(candidate['size']==q['source_catalogue']['bytes'] and candidate['sha256']==q['source_catalogue']['sha256'],'L8_named_catalogue_changed')
   if candidate==previous_named:named_record=candidate;break
   previous_named=candidate
  except RuntimeError as error:
   require(str(error)=='file changed during provenance capture: '+str(named),'L8_named_non_settling_failure:'+repr(error));previous_named=None
  time.sleep(2)
 require(named_record is not None,'L8_two_exact_stable_named_catalogue_readbacks')
 write(O/'named-catalogue-publication.json',dict(source_object=q['source_catalogue'],catalogue=named_record,identical_bytes=True,new_Native_calls=0))
 plan=dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[]);packets={};restored={};source_counts={}
 for name in('source_import_inputs_baseline','threshold_inputs_confirmation_Test'):
  part=cat['parts'][name];packet=O/'packets'/name;packet.mkdir(parents=True)
  shutil.copyfile(resolve(part['objects']['bundle.json'],data_root=D),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',part['objects']['primary.tar.xz'])
  destination=O/'restored'/name;destination.parent.mkdir(exist_ok=True)
  receipt=restore_native_bundle(packet/'bundle.json',destination,compatibility='retain-regular-glog-aliases-v1');bundle=load(packet/'bundle.json')
  require(len(bundle['members'])==part['members'] and bundle['expanded_bytes']==part['expanded_bytes'],'L8_gallery_full_part_inventory')
  write(O/(name+'-restoration.json'),receipt);packets[name]=packet;restored[name]=destination;guard()
 for expected in q['phase_expectations']:
  phase=expected['phase'];name='source_import_inputs_baseline'if phase=='baseline'else'threshold_inputs_confirmation_Test'
  prefix='Jump12-L8-actual-DATA4-baseline8-20261203-r1/baseline/native'if phase=='baseline'else cat['recognition_job']+'/'+phase+'/native'
  identity='classic-rs-l8-'+phase;source_counts[identity]=expected
  plan['cases'].append(dict(id=identity,scale_group=identity,title_mode='pattern',context_title='Classic · Rs · TauH0, C = 0,25 нФ · L8 · '+phase+' · Same-Matrix; Train остановлен по бюджету',native_directory=str(restored[name]/prefix),bundle=file_record(packets[name]/'bundle.json'),primary=cat['parts'][name]['objects']['primary.tar.xz'],primary_member_prefix=prefix,source_catalog=dict(relative_path=named.relative_to(AR).as_posix(),bytes=named_record['size'],sha256=named_record['sha256'])))
 require(len(plan['cases'])==3,'L8_gallery_three_phases')
 write(O/'gallery-plan.json',plan);P.mkdir();prepared=prepare(O/'gallery-plan.json',P/'prepared')
 require(prepared['observations']==24 and len(prepared['cases'])==3,'L8_gallery_all24_observations')
 for row in prepared['cases']:
  expected=source_counts[row['id']];require(all(row['counts'].get(k)==v for k,v in expected['counts'].items()) and row['model_revision']==expected['model_revision'] and row['frozen_model_verified'],'L8_gallery_independent_metrics_differ')
 write(O/'independent-reader.json',dict(execution='completed',validity='valid',source_catalogue=named_record,cases=prepared['cases'],complete_observations=24,new_Native_calls=0,source_Train_process_error_and_incomplete_capture_preserved=True,source_runtime_not_reattested=True,scientific_verdict=None));gc.collect();guard()
 thresholds={identity:row['effective_threshold']for identity,row in source_counts.items()}
 for channel in('soma','lt_potential'):
  write(O/'progress.pending.json',dict(phase='render-'+channel,observations=24));os.replace(O/'progress.pending.json',O/'progress.json')
  result=render(P/'prepared/sources.json',P/channel,matplotlib_libs=q['plotting_site'],channel_source=channel,decision_thresholds=thresholds if channel=='lt_potential'else None)
  require(len(result['figures'])==24,'L8_gallery_figure_population');gc.collect();guard()
 (P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><title>Classic Rs: сохранённая модель L8</title><style>body{margin:24px;font:18px system-ui}a{display:block;margin:20px}</style><h1>Classic/Rs: модель L8 после отказа полной истории</h1><p>Все24 реакции: baseline, настоящее подтверждение выбранного порога и отдельный frozen Test. Исходный Train завершился process_error/oom-kill с неполным runtime capture; его физический DATA4 сохранён и штатно импортирован. Статус обучения BudgetExhausted не повышен до Exact. Подтверждение и Test дают1 TP,1 FP,6 TN; целевой выход482,5мс, через2,5мс после последнего входа. Historical Same-Matrix, не независимый holdout. Графики показывают все участки сомы и реальный LT-потенциал с входами и событиями выхода; доступны полные и увеличенные виды.</p><a href="soma/index.html">Участки сомы и входные импульсы: все24 реакции</a><a href="lt_potential/index.html">Потенциал LT, действительный порог и события: все24 реакции</a></html>','utf8')
 write(P/'summary.json',dict(cases=prepared['cases'],observations=24,figure_sets=48,new_Native_calls=0,visual_review_complete=False,scientific_verdict=None));shutil.copytree(P,cache)
 sources={p.relative_to(P).as_posix():file_record(p)for p in P.rglob('*')if p.is_file()};previous=stable=None
 for attempt in range(6):
  guard()
  try:
   require(set(sources)=={p.relative_to(cache).as_posix()for p in cache.rglob('*')if p.is_file()},'L8_cache_namespace_changed');actual={n:file_record(cache/n)for n in sources};require(all((actual[n]['size'],actual[n]['sha256'])==(r['size'],r['sha256'])for n,r in sources.items()),'L8_cache_bytes_changed')
   if actual==previous:stable=actual;break
   previous=actual
  except RuntimeError as e:
   require(str(e).startswith('file changed during provenance capture: '+str(cache)),'L8_non_settling_failure:'+repr(e));previous=None
  time.sleep(2)
 require(stable is not None,'L8_two_complete_stable_cache_reads');write(O/'cache-files.json',dict(files=stable));write(O/'cache-readback.json',dict(files=len(stable),bytes=sum(r['size']for r in stable.values()),two_complete_stable_readbacks=True))
 require(_source_snapshot(A,q['actor_commit'])==before and file_record(named)==named_record,'L8_gallery_sources_changed')
 files={'producer/worker.py':C/'worker.py','producer/producer.py':C/'producer.py','producer/request.json':C/'request.json'}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 create_native_bundle(files,O/'metadata-primary',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store_data2(O/'metadata-primary'/n,D)for n in('bundle.json','primary.tar.xz')}
 catalogue=dict(kind='timelearner_L8_independent24_gallery48',schema_version=1,objects=objects,cases=prepared['cases'],source_catalogue=named_record,complete_observations=24,figure_sets=48,cache=str(cache),cache_files=len(stable),two_complete_stable_cache_readbacks=True,visual_review_complete=False,new_Native_calls=0,source_failure_preserved=True,scientific_verdict=None)
 write(O/'catalogue.json',catalogue);ref=store_data2(O/'catalogue.json',D)
 for obj in [ref,*objects.values()]:resolve(obj,data_root=D)
 guard();write(O/'terminal.json',dict(execution='completed',validity='valid',catalogue=ref,objects=objects,complete_observations=24,figure_sets=48,cache=str(cache),cache_files=len(stable),source_catalogue=named_record,visual_review_complete=False,new_Native_calls=0,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
finally:
 stop.set()
 if thread is not None:thread.join(timeout=15)
 if pl is not None:pub.release(pl['token'],note='Exact14KiB L8 named catalogue publication ended')
 if dl is not None:disk.release(dl['token'],note='L8 closed24 independent reader and figures ended; no Native')
 if lease is not None:pool.release(lease['token'],note='L8 closed24 independent reader and figures ended; no Native')
