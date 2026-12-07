from pathlib import Path
import datetime,gc,hashlib,html,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/timelearner-refactor');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);libs=Path('/home/user/.local/lib/python3.10/site-packages');sys.path[:0]=[str(libs),str(A)];arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');os.environ.update(MPLCONFIGDIR=str(O/'mpl-config'),NMSDK_STRUCTTRAIN_ARCHIVE_ROOT=str(arc),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.lt_decision_reports import render_lt_decisions
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime

def load(p):return json.loads(p.read_bytes())
def encoded(v):return(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8')
def write(p,v):
 with p.open('xb')as f:f.write(encoded(v));f.flush();os.fsync(f.fileno())
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()and shutil.disk_usage(B).free>=q['minimum_free_bytes']+512*1024**2;source=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4');catalogue=arc/q['catalogue_relative'];cr=file_record(catalogue);assert cr['sha256']==q['catalogue_sha256'];cat=load(catalogue);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(source,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=512*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[];begun=time.monotonic()

def guard():assert not errors and time.monotonic()-begun<14000 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=q['minimum_free_bytes'] and _allocated_output_bytes(O)<=512*1024**2;pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 write(O/'plotting-runtime.json',plotting_runtime());bundle=resolve(cat['bundle'],arc);br=file_record(bundle);cases=[];names=['candidate-Classic-Rs','baseline-Classic-Rs']
 for i,name in enumerate(names):
  cases.append(dict(id='elder-classic-rs-'+str(i),scale_group='elder-classic-rs-pair',title_mode='pattern',context_title='Classic · сопротивления кончиков · '+('сохранённая модель A'if i==0 else'сохранённая модель B')+' · одна вычислительная среда · проверка на обучающей матрице',native_directory=str(source/(name+'-frozen-test')/'native'),bundle=br,primary=cat['primary'],primary_member_prefix='source-2/'+name+'-frozen-test/native',source_catalog=dict(relative_path=q['catalogue_relative'],bytes=cr['size'],sha256=cr['sha256'])))
 write(O/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=cases));prepared=prepare(O/'gallery-plan.json',O/'prepared');assert prepared['observations']==16;figures=render(O/'prepared/sources.json',O/'figures',matplotlib_libs=libs);assert len(figures['figures'])==16;sections=[];reports=[]
 for i,name in enumerate(names):
  native=source/(name+'-frozen-test')/'native';spec,observations=load_physical_model_data_evaluation(native/'evaluation.json');metrics=load(O/'prepared/audits'/('elder-classic-rs-'+str(i)+'.json'))['metrics'];assert all(metrics['pooled_counts'][k]==v for k,v in dict(TP=1,FP=1,FN=0,TN=6).items());dest=O/('LT-'+str(i));dest.mkdir();r=render_lt_decisions(spec,observations,metrics['effective_threshold'],dest,include_native_tiles=False,context_label='Classic; Rs; '+('модель A'if i==0 else'модель B')+'; одна среда; 1TP/1FP/6TN');assert r['all_declared_trials_rendered']and r['all_observations_complete']and not r['native_observations_changed'];write(O/('LT-'+str(i)+'.json'),r);reports.append(r)
  for trial in r['trials']:
   view=next(v for v in trial['views']if v['view']=='overview');image='LT-'+str(i)+'/'+trial['folder']+'/'+next(n for n in view['files']if n.endswith('.png'));sections.append('<section><h2>'+html.escape(('Модель A'if i==0 else'Модель B')+'; '+trial['sample_id'])+'</h2><div class="canvas"><img src="'+image+'"></div></section>')
  guard();gc.collect()
 (O/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Classic/Rs: два сохранённых состояния</title><style>body{font:16px system-ui;margin:24px}.canvas{overflow-x:auto}img{width:1920px;max-width:none}section{border-top:1px solid #ccd}</style><h1>Classic/Rs: два сохранённых состояния в одной вычислительной среде</h1><p>Оба дали 1 TP / 1 FP / 6 TN. Целевой спайк следует за последним входом на3 и3,5мс. Модель и порог фиксированы; обучающая матрица использована при подборе порога. Сходимость обучения и независимая проверка не заявляются.</p><p><a href="figures/index.html">Потенциалы всех участков сомы и реальные входные импульсы для16 проб</a></p>'+''.join(sections),'utf8');assert not errors and _source_snapshot(A,q['actor_commit'])==before and file_record(catalogue)==cr;files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json'}
 for p in O.rglob('*'):
  if p.is_file()and'mpl-config'not in p.relative_to(O).parts:files['report/'+p.relative_to(O).as_posix()]=p
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);primary=store(O/'bundle/primary.tar.xz',arc);reference=store(O/'bundle/bundle.json',arc);receipt=dict(kind='timelearner_Elder_saved_Classic_Rs_pair_actual_Soma_LT_report',schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogue=cr,cases=2,primary_observations_audited_and_rendered=16,manual_visual_QA_pending=True,new_native_model_calls=0,scientific_verdict=None);p=arc/'experiments/2026-11-30/Elder-ClassicRs-pair-Soma-LT-report-20261130.json';raw=encoded(receipt);write(p,receipt);fr=None;previous=None
 for i in range(6):
  try:
   now=file_record(p);assert now['size']==len(raw)and now['sha256']==hashlib.sha256(raw).hexdigest()
   if previous==now:fr=now;break
   previous=now
  except(OSError,RuntimeError,ValueError):previous=None
  time.sleep(2)
 assert fr is not None;write(O/'terminal.json',dict(execution='completed',receipt=receipt,catalogue=fr,local_viewer=str(O/'index.html'),shared_readable_cache_pending=True,manual_visual_QA_pending=True,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),no_native_retry=True,primary_sources_unchanged=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Finite16 observation report closed; no Native calls. Local output is bounded reproducible cache.')
