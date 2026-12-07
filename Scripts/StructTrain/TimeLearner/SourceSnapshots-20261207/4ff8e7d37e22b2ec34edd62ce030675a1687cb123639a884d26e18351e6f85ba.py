from tl_remote_api_20261130 import *
w=r'''from pathlib import Path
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
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];catalogue=arc/q['catalogue_relative'];cr=file_record(catalogue);assert cr['sha256']==q['catalogue_sha256'];cat=load(catalogue);sources=[B/'readbacks'/('rs-fourth-reset-baseline17-20261130-'+order)for order in ['target-first','foil-first']];assert shutil.disk_usage(B).free>=16*1024**3+512*1024**2;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),*[(s,'read')for s in sources],(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=512*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[];started=time.monotonic();lock=threading.Lock()
def guard():
 if errors:raise RuntimeError('fourth_gallery_watchdog_failed:'+repr(errors))
 if time.monotonic()-started>14000:raise RuntimeError('fourth_gallery_wall_budget')
 if(C/'cancel.request').exists():raise RuntimeError('fourth_gallery_cancel_requested')
 if shutil.disk_usage(B).free<16*1024**3:raise RuntimeError('fourth_gallery_disk_floor')
 if _allocated_output_bytes(O)>512*1024**2:raise RuntimeError('fourth_gallery_output_budget')
 with lock:pool.heartbeat(lease['token'],ttl_seconds=900)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc()));write(O/'watchdog-failure.json',errors[-1]);import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 write(O/'plotting-runtime.json',plotting_runtime());br=file_record(resolve(cat['bundle'],arc));cases=[dict(id=order,scale_group='classic-rs-fourth-reset',title_mode='pattern',context_title='Classic · сопротивления кончиков · фиксированная модель · изменение четвёртого входа · '+order,native_directory=str(source/'native'),bundle=br,primary=cat['primary'],primary_member_prefix='source-'+str(i+2)+'/native',source_catalog=dict(relative_path=q['catalogue_relative'],bytes=cr['size'],sha256=cr['sha256']))for i,(order,source)in enumerate(zip(['target-first','foil-first'],sources))];write(O/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=cases));p=prepare(O/'gallery-plan.json',O/'prepared');assert p['observations']==4;r=render(O/'prepared/sources.json',O/'figures',matplotlib_libs=libs);assert len(r['figures'])==4;sections=[]
 for case in cases:
  native=Path(case['native_directory']);spec,observations=load_physical_model_data_evaluation(native/'evaluation.json');metrics=load(O/'prepared/audits'/(case['id']+'.json'))['metrics'];assert metrics['validity']=='valid';dest=O/('LT-'+case['id']);dest.mkdir();lr=render_lt_decisions(spec,observations,metrics['effective_threshold'],dest,include_native_tiles=False,context_label='Classic; Rs; исходный и задержанный четвёртый вход; '+case['id']);assert lr['all_declared_trials_rendered']and lr['all_observations_complete']and not lr['native_observations_changed'];write(O/('LT-'+case['id']+'.json'),lr)
  for row in lr['trials']:
   view=next(v for v in row['views']if v['view']=='overview');png=next(n for n in view['files']if n.endswith('.png'));sections.append('<section><h2>'+html.escape(case['id']+' · '+row['sample_id'])+'</h2><div class="canvas"><img src="'+dest.name+'/'+row['folder']+'/'+png+'"></div></section>')
  guard();gc.collect()
 (O/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Classic/Rs: время четвёртого входа</title><style>body{font:16px system-ui;margin:24px}.canvas{overflow-x:auto}img{width:1920px;max-width:none}section{border-top:1px solid #ccd}</style><h1>Classic/Rs: исходный и задержанный четвёртый импульс</h1><p>Модель и порог фиксированы. Каждый из двух паттернов проверен первым в отдельном запуске и после другого паттерна со сбросом. Исходный вызывает спайк, задержанный — молчание. Общая необходимость четвёртого импульса и завершение обучения не доказаны.</p><p><a href="figures/index.html">Потенциалы всех участков сомы, реальные входы и детали четырёх проб</a></p>'+''.join(sections),'utf8');assert _source_snapshot(A,q['actor_commit'])==before and file_record(catalogue)==cr and not errors;files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for path in O.rglob('*'):
  if path.is_file()and'mpl-config'not in path.relative_to(O).parts:files['report/'+path.relative_to(O).as_posix()]=path
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind='timelearner_Classic_Rs_fourth_reset_Soma_LT_report',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogue=cr,Soma_trials=4,LT_trials=4,manual_visual_QA_pending=True,independent_restore_pending=True,new_native_model_calls=0,scientific_verdict=None);p=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(receipt,ensure_ascii=False,indent=2,allow_nan=False)+chr(10)).encode('utf8');p.write_bytes(raw);previous=None
 for attempt in range(6):
  try:
   rec=file_record(p);assert rec['size']==len(raw)and rec['sha256']==hashlib.sha256(raw).hexdigest()
   if rec==previous:break
   previous=rec
  except(OSError,RuntimeError,ValueError):previous=None
  time.sleep(2)
 else:raise RuntimeError('owned_gallery_catalogue_not_settled')
 write(O/'terminal.json',dict(execution='completed',receipt=receipt,catalogue=rec,local_viewer=str(O/'index.html'),manual_visual_QA_pending=True,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),no_Native_retry=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Four closed causal-control observations rendered; no model calculations repeated.')
'''
j='ClassicRs-baseline-fourth-reset-Soma-LT-report-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(job_id=j,unit='timelearner-'+j,base='/media/user/Data/TimeLearnerRefactor',actor='/media/user/Data/TimeLearnerRefactor/operators/fourth-reset-78a95aff-20261130',actor_commit='78a95aff906d1099d9a02edab8f8a414a4e2a53c',matplotlib_libs='/media/user/Data/TimeLearnerRefactor/plot-venv-a1/lib/python3.12/site-packages',archive='/media/user/Data/Nmsdk-StructTrainExpArchive',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',catalogue_relative='experiments/2026-11-30/ClassicRs-baseline-fourth-reset-full-primary-20261130.json',catalogue_sha256='a18afa18f837525a2101dc71b035d904fe76ac6d52c2fcb763e58fcc7e6b38a1',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('17',q['base'],j,D,memory=5*1024**3,wall=14500))
