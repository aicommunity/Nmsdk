from pathlib import Path
import datetime,gc,hashlib,html,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);libs=Path(q['matplotlib_libs']);sys.path[:0]=[str(libs),str(A)];arc=Path(q['archive']);os.environ.update(MPLCONFIGDIR=str(O/'mpl-config'),NMSDK_STRUCTTRAIN_ARCHIVE_ROOT=str(arc),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.lt_decision_reports import render_lt_decisions
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];reader=B/'readbacks'/q['reader_job'];waiting_since=time.monotonic()
while True:
 if(reader/'failure.json').exists():raise RuntimeError('source_independent_reader_failed')
 if(C/'cancel.request').exists()or time.monotonic()-waiting_since>3600:raise RuntimeError('gallery_reader_wait_stopped')
 if(reader/'terminal.json').is_file():
  terminal=load(reader/'terminal.json');assert terminal['execution']=='completed'and terminal['receipt']['observations_reaudited']==32
  owner=load(reader/'owner.json');stat=Path('/proc')/str(owner['pid'])/'stat'
  if not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X']:break
 time.sleep(10)
sources=[reader/('restored-'+role)/('source-'+str(index))/'native'for role in ['baseline','candidate']for index in [2,5]];assert all(p.is_dir()for p in sources);assert shutil.disk_usage(B).free>=16*1024**3+1024**3;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(reader,'read'),(libs,'read'),(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=5*1024**3,disk_bytes=1024**3));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[];started=time.monotonic();lock=threading.Lock()

def guard():
 if errors:raise RuntimeError('fourth_gallery_watchdog_failed:'+repr(errors))
 if time.monotonic()-started>14000:raise RuntimeError('fourth_gallery_wall_budget')
 if(C/'cancel.request').exists():raise RuntimeError('fourth_gallery_cancel_requested')
 if shutil.disk_usage(B).free<16*1024**3:raise RuntimeError('fourth_gallery_disk_floor')
 if _allocated_output_bytes(O)>1024**3:raise RuntimeError('fourth_gallery_output_budget')
 with lock:pool.heartbeat(lease['token'],ttl_seconds=900)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc()));write(O/'watchdog-failure.json',errors[-1]);import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 write(O/'plotting-runtime.json',plotting_runtime());cases=[];catalogues={}
 for role in ['baseline','candidate']:
  item=q['catalogues'][role];catalogue=arc/item['relative'];cr=file_record(catalogue);assert cr['sha256']==item['sha256'];cat=load(catalogue);catalogues[role]=dict(record=cr,receipt=cat);br=file_record(resolve(cat['bundle'],arc))
  for phase,index in [('continuous',2),('reset',5)]:
   source=reader/('restored-'+role)/('source-'+str(index))/'native';cases.append(dict(id=role+'-'+phase,scale_group='classic-rs-short-'+role,title_mode='pattern',context_title='Classic · настройка сопротивлений · цель последней · '+('сохранение динамики'if phase=='continuous'else'сброс перед каждым паттерном'),native_directory=str(source),bundle=br,primary=cat['primary'],primary_member_prefix='source-'+str(index)+'/native',source_catalog=dict(relative_path=item['relative'],bytes=cr['size'],sha256=cr['sha256'])))
 write(O/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=cases));p=prepare(O/'gallery-plan.json',O/'prepared');assert p['observations']==32;r=render(O/'prepared/sources.json',O/'figures',matplotlib_libs=libs);assert len(r['figures'])==32;sections=[]
 for case in cases:
  native=Path(case['native_directory']);spec,observations=load_physical_model_data_evaluation(native/'evaluation.json');metrics=load(O/'prepared/audits'/(case['id']+'.json'))['metrics'];assert metrics['validity']=='valid';dest=O/('LT-'+case['id']);dest.mkdir();lr=render_lt_decisions(spec,observations,metrics['effective_threshold'],dest,include_native_tiles=False,context_label=case['context_title']);assert lr['all_declared_trials_rendered']and lr['all_observations_complete']and not lr['native_observations_changed'];write(O/('LT-'+case['id']+'.json'),lr)
  for row in lr['trials']:
   view=next(v for v in row['views']if v['view']=='overview');png=next(n for n in view['files']if n.endswith('.png'));sections.append('<section><h2>'+html.escape(case['context_title']+' · '+row['sample_id'])+'</h2><div class="canvas"><img src="'+dest.name+'/'+row['folder']+'/'+png+'"></div></section>')
  guard();gc.collect()
 (O/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Classic/Rs: влияние сохранённой динамики</title><style>body{font:16px system-ui;margin:24px}.canvas{overflow-x:auto}img{width:1920px;max-width:none}section{border-top:1px solid #ccd}</style><h1>Classic/Rs: короткий поток, цель последней, влияние сброса</h1><p>Два сохранённых состояния нейрона. Все восемь паттернов при сохранении динамики и при сбросе: потенциалы участков сомы, фактические входные импульсы, потенциал низкопороговой зоны, фиксированный порог и зарегистрированные спайки. У каждой модели дополнительные ранние целевые спайки исчезают при сбросе. Счётчики во всех четырёх случаях: 1 TP, 1 FP, 6 TN. Сходимость обучения и устойчивость ко всем порядкам не установлены.</p><p><a href="figures/index.html">Потенциалы всех участков сомы: 32 полные реакции с деталями</a></p>'+''.join(sections),'utf8');assert _source_snapshot(A,q['actor_commit'])==before and not errors
 for item in catalogues.values():assert file_record(Path(item['record']['path']))==item['record']
 files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for path in O.rglob('*'):
  if path.is_file()and'mpl-config'not in path.relative_to(O).parts:files['report/'+path.relative_to(O).as_posix()]=path
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind='timelearner_Classic_Rs_short_matched_reset_two_model_Soma_LT_report',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogues={role:item['record']for role,item in catalogues.items()},independent_primary_reader=terminal['catalogue'],Soma_trials=32,LT_trials=32,manual_visual_QA_pending=True,independent_report_restore_pending=True,new_native_model_calls=0,scientific_verdict=None);target=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(receipt,indent=2,allow_nan=False)+chr(10)).encode('utf8');target.write_bytes(raw);time.sleep(2);record=file_record(target);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest();guard();write(O/'terminal.json',dict(execution='completed',receipt=receipt,catalogue=record,local_viewer=str(O/'index.html'),manual_visual_QA_pending=True,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),no_Native_retry=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Four closed causal-control observations rendered; no model calculations repeated.')
