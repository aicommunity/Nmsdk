from pathlib import Path
import os,sys,json,datetime,hashlib,time,threading,traceback,shutil,gc,html
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,arc,data=map(Path,[q[k]for k in ['base','actor','archive','data']]);O=B/'readbacks'/q['job_id'];P=O/'report';cache=data/'cache/timelearner'/q['job_id'];sys.path.insert(0,str(A));sys.path.insert(0,q['plotting_site']);os.environ.update(NMSDK_STRUCTTRAIN_ARCHIVE_ROOT=str(arc),MPLCONFIGDIR=str(O/'mpl-config'),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing,timing_html
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare,validate_plan
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.lt_decision_reports import render_lt_decisions
from Scripts.StructTrain.TimeLearner.report_cache import publish as publish_cache
def load(p):return json.loads(Path(p).read_bytes())
def require(v,why):
 if not v:raise RuntimeError(why)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)['file']
require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()and not cache.exists(),'fresh_gallery_required');require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256']and load(data/'data.root.json')['storage_id']==q['data_storage_id'],'gallery_storage_identity');before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');begun=time.monotonic()
while pool.inspect()['reserved']['slots']:
 require(time.monotonic()-begun<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'gallery_real_slot_wait');time.sleep(5)
require(shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_local_new_bytes']and shutil.disk_usage(data).free>=32*1024**3+q['maximum_cache_bytes'],'gallery_disk_admission');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(arc,'write'),(O,'write'),(Path(q['cases'][0]['native_directory']),'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=q['maximum_local_new_bytes']));vl=None;stop=threading.Event();errors=[];started=time.monotonic();lock=threading.Lock()
try:
 vl=volume.reserve(q['job_id']+'-cache',[dict(path=str(cache),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_cache_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  require(not errors,'gallery_watchdog_failed:'+repr(errors));require(not(C/'cancel.request').exists()and time.monotonic()-started<18000,'gallery_time_or_cancel');require(shutil.disk_usage(B).free>=q['minimum_free_bytes']and _allocated_output_bytes(O)<=q['maximum_local_new_bytes']-q['maximum_archive_new_bytes'],'gallery_local_bound');require(shutil.disk_usage(data).free>=32*1024**3 and(not cache.exists()or _allocated_output_bytes(cache)<=q['maximum_cache_bytes']),'gallery_cache_bound')
  with lock:pool.heartbeat(lease['token'],ttl_seconds=1200);volume.heartbeat(vl['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
 t=threading.Thread(target=watch,daemon=True);t.start();plans=[];sources=[]
 for case in q['cases']:
  cat=arc/case['catalogue']['relative_path'];catrec=file_record(cat);require(catrec['sha256']==case['catalogue']['sha256'],'source_catalogue_changed');receipt=load(cat);require(receipt['kind']=='timelearner_frozen_predeclared_M4_480ms_panel_primary'and receipt['complete_observations']==8 and receipt['model_revision']==case['model_revision']and receipt['threshold']==case['threshold'],'panel_source_scope_changed');packet=O/('packet-'+case['id']);packet.mkdir();shutil.copyfile(resolve(receipt['bundle'],arc),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',receipt['primary']);N=Path(case['native_directory'])if case['native_directory']else O/('restored-'+case['id'])/'source-panel/holdout/native';plan=dict(id=case['id'],scale_group=case['id'],title_mode='pattern',context_title=case['title'],native_directory=str(N),bundle=file_record(packet/'bundle.json'),primary=receipt['primary'],primary_member_prefix=receipt['native_directory_prefix'],source_catalog=dict(relative_path=case['catalogue']['relative_path'],bytes=catrec['size'],sha256=catrec['sha256']));validate_plan(dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[plan]))
  if not case['native_directory']:
   restoration=restore_native_bundle(packet/'bundle.json',N.parents[2],compatibility='retain-regular-glog-aliases-v1');require(restoration['archive_members_verified']==receipt['members'],'full_panel_primary_required');write(O/(case['id']+'-restoration.json'),restoration)
  plans.append(plan);sources.append(dict(id=case['id'],title=case['title'],catalogue=catrec,counts=receipt['counts'],threshold=case['threshold'],model_revision=case['model_revision'],native_directory=str(N),original_training_outcome=receipt['original_training_outcome'],original_status_not_promoted=True,primary_members=receipt['members'],remote_primary_restored=not bool(case['native_directory'])));guard()
 P.mkdir();write(O/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=plans));prepared=prepare(O/'gallery-plan.json',P/'prepared');require(prepared['observations']==16,'all16_panel_observations_required');rendered=render(P/'prepared/sources.json',P/'figures');require(len(rendered['figures'])==16,'all16_Soma_figures_required');sections=[]
 for source in sources:
  spec,observations=load_physical_model_data_evaluation(Path(source['native_directory'])/'evaluation.json');dest=P/source['id'];dest.mkdir();lt=render_lt_decisions(spec,observations,source['threshold'],dest,include_native_tiles=False,context_label=source['title']+'; fixed model/threshold; repeated target is control');require(lt['all_declared_trials_rendered']and lt['all_observations_complete']and not lt['native_observations_changed'],'all16_LT_views_required');write(P/(source['id']+'-LT.json'),lt,P);audit=load(P/'prepared/audits'/(source['id']+'.json'));timing=summarize_trial_timing(spec,observations,audit['metrics']);write(O/(source['id']+'-timing.json'),timing);views=[]
  for trial in lt['trials']:
   for view in trial['views']:
    png=next(n for n in view['files']if n.endswith('.png'));link=source['id']+'/'+trial['folder']+'/'+png;views.append('<figure><div class="canvas"><img loading="lazy" src="'+html.escape(link,quote=True)+'"></div><figcaption>'+html.escape(trial['sample_id']+' · '+view['view'])+'</figcaption></figure>')
  sections.append('<section><h2>'+html.escape(source['title']+' '+str(source['counts']))+'</h2>'+timing_html(timing)+''.join(views)+'</section>');del spec,observations,lt,audit;gc.collect();guard()
 (P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><title>Classic/Branch: дополнительные паттерны</title><style>body{margin:24px;font:16px system-ui}.canvas{overflow-x:auto}img{max-width:none}section{border-top:1px solid #ccd}</style><h1>Classic и Branch: по семь дополнительных паттернов M=4, 480 мс</h1><p>Модель и порог каждого состояния фиксированы. Повторная цель предъявляется шестой (технический индекс5) и не является новым независимым положительным примером. Показаны все входные импульсы, сигналы сомы и решения LT, реальные пороги и события. Исходный Train Branch имеет неизвестный итог после внешнего timeout; новая оценка его не меняет. Масштаб сохранён, широкие виды прокручиваются.</p><a href="figures/index.html">Все потенциалы сомы с входными импульсами</a>'+''.join(sections)+'</html>',encoding='utf8');write(P/'summary.json',dict(sources=sources,observations=16,new_Native_calls=0,visual_QA_complete=False),P);entries=[p.relative_to(P).as_posix()for p in P.rglob('*')if p.is_file()];cache_rec=publish_cache(P,cache,data,entries=entries,indexes=['index.html','figures/index.html'],maximum_bytes=q['maximum_cache_bytes']);require(_source_snapshot(A,q['actor_commit'])==before,'gallery_actor_changed');guard();report=dict(kind='timelearner_two_frozen_negative_panel_gallery',schema_version=1,sources=sources,cache=cache_rec,Soma_observations=16,LT_observations=16,Branch_primary_independently_restored_and_reanalysed=True,Classic_primary_bound_to_archive_and_reanalysed_on_original_host=True,new_Native_calls=0,full_visual_QA_pending=True,source_runtime_not_reattested=True,scientific_verdict=None);write(O/'report.json',report);files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for p in O.glob('*.json'):files['analysis/'+p.name]=p
 body=create_native_bundle(files,O/'proof-bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);require((O/'proof-bundle/bundle.json').stat().st_size+(O/'proof-bundle/primary.tar.xz').stat().st_size<=q['maximum_archive_new_bytes'],'gallery_proof_bound');catalogue=dict(**report,bundle=store(O/'proof-bundle/bundle.json',arc),primary=store(O/'proof-bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes']);cr=write(arc/'experiments/2026-12-01'/(q['job_id']+'.json'),catalogue,arc);write(O/'terminal.json',dict(execution='completed',catalogue=cr,receipt=catalogue,shared_viewer=str(cache/'index.html'),UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 if O.exists():write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),source_primary_retained=True,new_Native_calls=0))
 raise
finally:
 stop.set()
 if 't'in globals():t.join(15)
 if vl:volume.release(vl['token'],note='Two negative-panel gallery operation ended.')
 pool.release(lease['token'],note='Two negative-panel gallery operation ended; no simulator executed.')
