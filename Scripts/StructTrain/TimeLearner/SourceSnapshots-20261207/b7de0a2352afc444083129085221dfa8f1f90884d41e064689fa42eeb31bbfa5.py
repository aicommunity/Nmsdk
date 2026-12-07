from pathlib import Path
import os,sys,json,shutil,time,threading,traceback,gc
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,D=map(Path,[q['base'],q['actor'],q['data']]);O=B/'readbacks'/q['job_id'];P=O/'report';cache=D/'cache/timelearner'/q['job_id']
assert not O.exists() and not cache.exists();O.mkdir();log=(O/'renderer.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
sys.path[:0]=[str(A),q['plotting_site']];os.environ.update(MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
pool=disk=lease=dl=thread=None;stop=threading.Event();errors=[];started=time.monotonic()
def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
 if not value:raise ValueError(reason)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)
try:
 require(file_record(C/'producer.py')['sha256']==q['producer_sha256'] and _data_root(D)==D,'signal_zoom_source_or_data_changed')
 require(shutil.disk_usage(B).free>=34*1024**3 and shutil.disk_usage(D).free>=33*1024**3,'signal_zoom_disk_admission')
 before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
 lease=pool.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in[(A,'read'),(C,'read'),(O,'write'),*((Path(r['cache']),'read')for r in q['sources'])]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=2*1024**3))
 dl=disk.reserve(q['job_id'],[dict(path=str(v),access='write')for v in(cache,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=1024**3));write(O/'reservations.json',dict(main=lease,shared=dl));write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  require(not errors and time.monotonic()-started<12000 and not(C/'cancel.request').exists(),'signal_zoom_cancel_wall_or_monitor')
  require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=2*1024**3,'signal_zoom_local_budget')
  require(shutil.disk_usage(D).free>=32*1024**3 and(not cache.exists()or _allocated_output_bytes(cache)<=1024**3),'signal_zoom_cache_budget')
  pool.heartbeat(lease['token'],ttl_seconds=1200);disk.heartbeat(dl['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();P.mkdir();all_records=[];high_count=0;links=[]
 for spec in q['sources']:
  src=Path(spec['cache']);require(file_record(Path(spec['sources']['path']))==spec['sources'] and file_record(Path(spec['old_LT_manifest']['path']))==spec['old_LT_manifest'],'signal_zoom_original_binding_changed')
  old=load(src/'lt_potential/manifest.json');oldrows={r['id']:r for r in old['figures']};out=P/str(spec['observations']);out.mkdir()
  shutil.copytree(src/'prepared',out/'prepared');shutil.copytree(src/'soma',out/'soma');shutil.copyfile(src/'index.html',out/'index.html')
  thresholds={r['case_id']:r['decision_threshold']for r in old['figures']}
  require(all(thresholds[r['case_id']]==r['decision_threshold']for r in old['figures']),'signal_zoom_threshold_inconsistent')
  write(O/'progress.pending.json',dict(phase='rerender-LT-'+str(spec['observations']),new_Native_calls=0));os.replace(O/'progress.pending.json',O/'progress.json')
  result=render(out/'prepared/sources.json',out/'lt_potential',matplotlib_libs=q['plotting_site'],channel_source='lt_potential',decision_thresholds=thresholds)
  require(len(result['figures'])==spec['observations'],'signal_zoom_exact_observations')
  for row in result['figures']:
   previous=oldrows[row['id']]
   require(all(row[k]==previous[k]for k in('response','relative_stimulus_times','relative_spike_times','model_revision','decision_threshold','source_primary','source_observation')),'signal_zoom_scientific_evidence_changed')
   obs=load(out/'prepared'/row['source_observation']['path']);maximum=max(s['lt_potential']for s in obs['samples']);low,high=row['positive_full_view']['potential_limits'][0]
   require(low<=maximum<=high,'signal_zoom_clipped_measured_maximum')
   if row['decision_threshold']==100:
    require(maximum<1 and high<1 and row['threshold_clipped_in_positive_full_view'],'signal_zoom_high_threshold_still_compresses_response');high_count+=1
    require('Порог 100 выше масштаба' in (out/'lt_potential'/(row['id']+'-positive-full.svg')).read_text('utf8'),'signal_zoom_missing_out_of_range_threshold_annotation')
   all_records.append(dict(id=row['id'],potential_limits=[low,high],measured_LT_maximum=maximum,decision_threshold=row['decision_threshold'],classification=row['response'],threshold_outside_response_view=row['threshold_clipped_in_positive_full_view']))
  links.append('<a href="'+str(spec['observations'])+'/index.html">Все'+str(spec['observations'])+' реакций: сома и сигнал решения</a>');gc.collect();guard()
 require(len(all_records)==80 and high_count==48,'signal_zoom_finite_80_and48_high_threshold_checks')
 (P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><title>Масштаб зарегистрированных откликов</title><style>body{margin:24px;font:18px system-ui}a{display:block;margin:20px}</style><h1>Зарегистрированные реакции: исправленный масштаб</h1><p>Все80 сохранённых реакций. Масштаб отклика определяется отсчётами модели; высокий порог100 показан в полном диапазоне, а при увеличении подписан вне масштаба. Значения, входные импульсы, события, пороги и классификация не менялись. Пересчёт моделей не выполнялся. Все участки сомы перенесены из проверенных прежних галерей без изменения файлов.</p>'+''.join(links)+'</html>','utf8')
 write(O/'actual-80-readback.json',dict(execution='completed',validity='valid',observations=80,high_threshold_readability_checks=48,rows=all_records,new_Native_calls=0,classification_and_source_bytes_unchanged=True,scientific_verdict=None));shutil.copytree(P,cache)
 sources={p.relative_to(P).as_posix():file_record(p)for p in P.rglob('*')if p.is_file()};previous=stable=None
 for attempt in range(6):
  guard()
  try:
   require(set(sources)=={p.relative_to(cache).as_posix()for p in cache.rglob('*')if p.is_file()},'signal_zoom_cache_namespace');actual={n:file_record(cache/n)for n in sources};require(all((actual[n]['size'],actual[n]['sha256'])==(r['size'],r['sha256'])for n,r in sources.items()),'signal_zoom_cache_bytes')
   if actual==previous:stable=actual;break
   previous=actual
  except RuntimeError as error:
   require(str(error).startswith('file changed during provenance capture: '+str(cache)),'signal_zoom_non_settling_failure:'+repr(error));previous=None
  time.sleep(2)
 require(stable is not None,'signal_zoom_two_stable_cache_reads');write(O/'cache-files.json',dict(files=stable));require(_source_snapshot(A,q['actor_commit'])==before,'signal_zoom_actor_changed')
 files={'producer/worker.py':C/'worker.py','producer/producer.py':C/'producer.py','producer/request.json':C/'request.json'}
 for p in O.glob('*.json'):files['readback/'+p.name]=p
 create_native_bundle(files,O/'metadata-primary',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store_data2(O/'metadata-primary'/n,D)for n in('bundle.json','primary.tar.xz')}
 catalogue=dict(kind='timelearner_actual80_LT_signal_zoom_readability',schema_version=1,objects=objects,sources=q['sources'],observations=80,high_threshold_readability_checks=48,cache=str(cache),cache_files=len(stable),cache_bytes=sum(r['size']for r in stable.values()),two_complete_stable_cache_readbacks=True,new_Native_calls=0,scientific_data_unchanged=True,visual_review_complete=False,scientific_verdict=None)
 write(O/'catalogue.json',catalogue);ref=store_data2(O/'catalogue.json',D)
 for obj in [ref,*objects.values()]:resolve(obj,data_root=D)
 guard();write(O/'terminal.json',dict(execution='completed',validity='valid',catalogue=ref,objects=objects,observations=80,high_threshold_readability_checks=48,cache=str(cache),cache_files=len(stable),visual_review_complete=False,new_Native_calls=0,scientific_verdict=None))
except BaseException as error:
 write(O/'failure.json',dict(reason=repr(error),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
finally:
 stop.set()
 if thread is not None:thread.join(timeout=15)
 if dl is not None:disk.release(dl['token'],note='Actual80 signal-zoom rendering ended; no Native')
 if lease is not None:pool.release(lease['token'],note='Actual80 signal-zoom rendering ended; no Native')
