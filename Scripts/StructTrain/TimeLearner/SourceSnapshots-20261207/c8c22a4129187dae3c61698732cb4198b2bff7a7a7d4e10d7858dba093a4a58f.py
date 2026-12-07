from tl_remote_api_20261130 import *
worker=r'''from pathlib import Path
import datetime,gc,hashlib,html,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);libs=Path('/home/user/.local/lib/python3.10/site-packages');sys.path[:0]=[str(libs),str(A)];os.environ.update(MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.lt_decision_reports import render_lt_decisions
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();arc=Path(q['archive']);os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];catpath=arc/q['catalogue_relative'];cr=file_record(catpath);assert cr['sha256']==q['catalogue_sha256'];cat=load(catpath);source=B/'readbacks'/('COn-same-matrix-recognition-'+q['ip']+'-20261130-primary');index=cat['source_directories'].index(str(source));pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(source,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=512*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[];lock=threading.Lock();started=time.monotonic()
def guard():
 if errors:raise RuntimeError(repr(errors))
 if time.monotonic()-started>14000:raise RuntimeError('figure_wall_budget')
 if shutil.disk_usage(B).free<q['minimum_free_bytes']:raise RuntimeError('figure_disk_floor')
 if _allocated_output_bytes(O)>512*1024**2:raise RuntimeError('figure_output_budget')
 with lock:pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(dict(type=type(e).__name__,reason=repr(e)));write(O/'watchdog-failure.json',dict(errors=errors));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 write(O/'plotting-runtime.json',plotting_runtime());native=source/'frozen-test/native';case=dict(id='con-'+q['ip'],scale_group='con-'+q['ip'],title_mode='pattern',context_title=('Classic'if q['ip']=='12'else'Branch')+' · настройка числа синапсов и ёмкости · проверка на обучающей матрице · 1TP/6FP/1TN',native_directory=str(native),bundle=file_record(resolve(cat['bundle'],arc)),primary=cat['primary'],primary_member_prefix='source-'+str(index)+'/frozen-test/native',source_catalog=dict(relative_path=q['catalogue_relative'],bytes=cr['size'],sha256=cr['sha256']));write(O/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[case]));p=prepare(O/'gallery-plan.json',O/'prepared');assert p['observations']==8;r=render(O/'prepared/sources.json',O/'figures',matplotlib_libs=libs);assert len(r['figures'])==8;spec,observations=load_physical_model_data_evaluation(native/'evaluation.json');metrics=load(O/'prepared/audits'/('con-'+q['ip']+'.json'))['metrics'];assert all(metrics['pooled_counts'][k]==v for k,v in dict(TP=1,FP=6,FN=0,TN=1).items());lt=O/'LT';lt.mkdir();lr=render_lt_decisions(spec,observations,metrics['effective_threshold'],lt,include_native_tiles=False,context_label=('Classic'if q['ip']=='12'else'Branch')+'; C-On; диагностический Test');assert lr['all_declared_trials_rendered']and lr['all_observations_complete']and not lr['native_observations_changed'];write(O/'LT-report.json',lr);sections=[]
 for row in lr['trials']:
  view=next(v for v in row['views']if v['view']=='overview');png=next(n for n in view['files']if n.endswith('.png'));sections.append('<section><h2>'+html.escape(row['sample_id'])+'</h2><div class="canvas"><img src="LT/'+row['folder']+'/'+png+'"></div></section>')
 (O/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>C-On: фактический Test</title><style>body{font:16px system-ui;margin:24px}.canvas{overflow-x:auto}img{width:1920px;max-width:none}</style><h1>C-On: фактические реакции сохранённой модели</h1><p>1 TP / 6 FP / 0 FN / 1 TN. Обучение остановлено по бюджету; порог выбран на той же матрице и подтверждён реальным прогоном. Независимая положительная выборка и сходимость не заявляются.</p><p><a href="figures/index.html">Все участки сомы, все8 паттернов и реальные входы</a></p>'+''.join(sections),'utf8');guard();assert file_record(catpath)==cr and _source_snapshot(A,q['actor_commit'])==before;data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');assert load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3';target=data/'cache/timelearner'/q['job_id'];assert not target.exists();target.parent.mkdir(parents=True,exist_ok=True);volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');dlease=volume.reserve(q['job_id']+'-cache',[dict(path=str(target),access='write')],ttl_seconds=600,demands=dict(disk_bytes=256*1024**2))
 try:
  files=[p for p in O.rglob('*')if p.is_file()and'mpl-config'not in p.relative_to(O).parts];assert sum(p.stat().st_size for p in files)<=256*1024**2;target.mkdir()
  for src in files:
   dest=target/src.relative_to(O);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest);assert all(file_record(src)[k]==file_record(dest)[k]for k in ['size','sha256'])
 finally:volume.release(dlease['token'],note='Reproducible figure cache copied and byte verified; original primary archive unchanged.')
 write(O/'terminal.json',dict(execution='completed',source_catalogue=cr,primary_observations_audited_and_rendered=8,shared_cache=str(target/'index.html'),cache_files=len(files),manual_visual_QA_pending=True,original_Train_status='budget_exhausted',new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,new_native_model_calls=0));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='C-On8-pattern Soma/LT figures ended; no model calls.')
'''
for ip,b,floor,sha in [('17','/media/user/Data/TimeLearnerRefactor',16,'c6b97a7fceef62f5518002a7343d87bf5e1e6864675974015ff96f7d1b9d0d47'),('12','/home/user/Nmsdk-experiments',32,'b52fa8bff333555c4fe777724ce4e54e2a6ccdb117b25f4ae59d8031668b7f45')]:
 j='COn-frozen-Test-Soma-LT-gallery-'+ip+'-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();ast.parse(worker);(D/'worker.py').write_text(worker,'utf8');q=dict(job_id=j,unit='timelearner-'+j,ip=ip,base=b,actor=b+'/operators/count-C-factor-87cb3f4e-20261130',actor_commit='87cb3f4e1d7f8286aa27229840fc3d11bac8b8c2',minimum_free_bytes=floor*1024**3,archive='/media/user/Data/Nmsdk-StructTrainExpArchive'if ip=='17'else'/mnt/disk4tb/Nmsdk-StructTrainExpArchive',catalogue_relative='experiments/2026-11-30/COn-Train-actual-Test-complete-primary-'+ip+'-20261130-r2.json',catalogue_sha256=sha,archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(ip,control_dispatch(ip,b,j,D,memory=5*1024**3,wall=14500))
