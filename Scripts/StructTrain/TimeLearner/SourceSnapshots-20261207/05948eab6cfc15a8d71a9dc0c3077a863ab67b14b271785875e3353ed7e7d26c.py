from pathlib import Path
import base64,ctypes,datetime,hashlib,html,json,os,shutil,sys,threading,time,traceback,uuid
sys.dont_write_bytecode=True
B=Path('C:/Projects/TimeLearnerWorker');C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());out=B/'jobs'/q['job_id'];assert not out.exists();out.mkdir();log=(out/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
os.environ.update(NMSDK_STRUCTTRAIN_ARCHIVE_ROOT='//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',MPLCONFIGDIR=str(out/'mpl-config'))
sys.path[:0]=[q['matplotlib_libs'],q['actor']]
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
begun=time.monotonic();stop=threading.Event();errors=[]
def size(p):return sum(v.stat().st_size for v in p.rglob('*')if v.is_file())
def guard():
 assert not errors and time.monotonic()-begun<7200 and not(C/'cancel.request').exists()
 assert shutil.disk_usage(B).free>=32*1024**3 and size(out)<=8*1024**3
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256']
def watch():
 while not stop.wait(15):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True)
try:
 guard();api,k=_kernel();memory=api.Memory();memory.length=ctypes.sizeof(memory);api.check(api.memory_status(ctypes.byref(memory)));assert memory.available_physical>=12*1024**3
 whole=api.create_job(None,'Local\\TimeLearnerGallery-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=64;limits.job_memory=8*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));write(out/'whole-controller-limits.json',api.limits(whole));h=k.OpenProcess(0x101000,False,os.getpid())
 try:write(out/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 before=_source_snapshot(Path(q['actor']),q['actor_commit']);write(out/'source-before.json',before);thread.start()
 archive=Path(os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']);assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';catalogue_path=archive/q['catalogue_relative'];r=file_record(catalogue_path);assert all(r[k]==q['catalogue'][k]for k in ['size','sha256']);cat=load(catalogue_path);assert cat['kind']=='timelearner_actual_ClassicGen_diagnostic_frozen_Test_primary'and cat['members']==6765 and cat['expanded_bytes']==1875964563 and cat['source_Train_outcome']=='invalid_observation'
 write(out/'plotting-runtime.json',plotting_runtime());(out/'packet').mkdir()
 bundle=resolve(cat['bundle'],archive);shutil.copyfile(bundle,out/'packet/bundle.json')
 write(out/'packet/primary.tar.xz.archive.json',cat['primary'])
 restored=out/'restored';restore=restore_native_bundle(out/'packet/bundle.json',restored,compatibility=RETAIN_ALIASES)
 write(out/'restoration.json',restore);guard()
 prefix='frozen-test/native';bundle_record=file_record(out/'packet/bundle.json')
 native=restored/prefix;assert native.is_dir()
 plan=dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[dict(
  id='win14-classicgen-frozen',scale_group='win14-classicgen-frozen',title_mode='pattern',
  context_title='Classic · Rs · Gen · фактическая модель после остановки обучения · Same-Matrix',
  native_directory=str(native),bundle=bundle_record,primary=cat['primary'],
  primary_member_prefix=prefix,source_catalog=dict(relative_path=q['catalogue_relative'],bytes=q['catalogue']['size'],sha256=q['catalogue']['sha256']))])
 write(out/'gallery-plan.json',plan)
 prepared=prepare(out/'gallery-plan.json',out/'prepared');assert prepared['observations']==8
 figures=render(out/'prepared/sources.json',out/'figures',matplotlib_libs=Path(q['matplotlib_libs']))
 assert len(figures['figures'])==8;write(out/'gallery-summary.json',prepared);guard()
 from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
 from Scripts.StructTrain.TimeLearner.lt_decision_reports import render_lt_decisions
 import html
 spec,observations=load_physical_model_data_evaluation(native/'evaluation.json');metrics=load(out/'prepared/audits/win14-classicgen-frozen.json')['metrics']
 assert all(metrics['pooled_counts'][k]==v for k,v in dict(TP=1,FP=4,FN=0,TN=3).items())
 (out/'LT-views').mkdir();lt=render_lt_decisions(spec,observations,metrics['effective_threshold'],out/'LT-views',include_native_tiles=False,context_label='Classic Rs Gen; actual frozen DATA; Same-Matrix; TP1/FP4/TN3');assert lt['all_declared_trials_rendered']and lt['all_observations_complete']and not lt['native_observations_changed'];write(out/'LT-report.json',lt)
 by_id={r['trial_id']:r for r in metrics['trials']};sections=[]
 for trial in lt['trials']:
  images=[]
  for view in trial['views']:
   name=next(n for n in view['files']if n.endswith('.png'));images.append('<figure><div class="canvas"><img src="LT-views/'+html.escape(trial['folder']+'/'+name,quote=True)+'" loading="lazy"></div><figcaption>'+html.escape(view['view'])+'</figcaption></figure>')
  sections.append('<section><h2>'+html.escape(trial['sample_id']+' — '+by_id[trial['trial_id']]['classification'])+'</h2>'+''.join(images)+'</section>')
 viewer='<!doctype html><html lang="ru"><meta charset="utf-8"><title>Classic Rs Gen: soma и LT</title><style>body{margin:24px;font:16px system-ui}.canvas{overflow-x:auto}img{max-width:none}section{border-top:1px solid #ccd}</style><h1>Classic Rs Gen: фактический frozen Test</h1><p>Полные восемь проб:1TP/4FP/0FN/3TN. Train:invalid_observation; Same-Matrix. На графиках зарегистрированы LTZone.Potential, действующий порог, входные импульсы и события спайка. Масштаб сохраняется, широкие виды прокручиваются по горизонтали.</p><p><a href="figures/index.html">Сома и фактические входы для всех восьми паттернов</a></p>'+''.join(sections)+'</html>'
 (out/'index.html').write_text(viewer,encoding='utf8');guard()
 data=Path('//10.245.1.15/E/Nmsdk-StructTrainExpData');assert load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3';cache=data/'cache/timelearner'/q['job_id'];assert not cache.exists()and shutil.disk_usage(data).free>=16*1024**3+512*1024**2;cache.mkdir()
 for folder in ['prepared','figures','LT-views']:shutil.copytree(out/folder,cache/folder)
 for name in ['gallery-plan.json','gallery-summary.json','plotting-runtime.json','restoration.json','LT-report.json','index.html']:shutil.copyfile(out/name,cache/name)
 shutil.copyfile(C/'request.json',cache/'producer-request.json');shutil.copyfile(C/'worker.py',cache/'producer.py');assert size(cache)<=512*1024**2
 names=[p.relative_to(cache).as_posix()for p in cache.rglob('*')if p.is_file()]
 def original(n):return C/'worker.py'if n=='producer.py'else C/'request.json'if n=='producer-request.json'else out/n
 expected={n:file_record(original(n))for n in names};previous=None;rows=None;settling=[]
 for attempt in range(6):
  try:
   current={n:file_record(cache/n)for n in names};assert all(current[n]['size']==v['size']and current[n]['sha256']==v['sha256']for n,v in expected.items())
   if current==previous:rows=current;break
   previous=current
  except BaseException as e:settling.append(dict(attempt=attempt,reason=str(e)));previous=None
  time.sleep(2)
 assert rows is not None,'cache_requires_two_complete_stable_readbacks';write(out/'cache-files.json',rows);write(out/'cache-readback.json',dict(two_complete_stable_readbacks=True,files=len(rows),bytes=sum(x['size']for x in rows.values()),settling=settling));assert _source_snapshot(Path(q['actor']),q['actor_commit'])==before;write(out/'source-after.json',before);guard()
 write(out/'terminal.json',dict(execution='completed',validity='all8_primary_observations_audited_and_rendered',catalogue=q['catalogue'],counts=cat['counts'],source_Train_outcome='invalid_observation',protocol='historical_same_matrix',observations=8,primary_members_verified=len(load(out/'packet/bundle.json')['members']),cache=str(cache),html_viewer=str(cache/'index.html'),cache_files=file_record(out/'cache-files.json'),visual_review_complete=False,source_unchanged=True,new_model_calls=0,scientific_verdict=None))
except BaseException as e:
 write(out/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),new_model_calls=0,source_archive_unchanged=True));traceback.print_exc();raise
finally:
 stop.set()
 if thread.is_alive():thread.join(20)
