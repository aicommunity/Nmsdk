from tl_remote_api_20261130 import *
import importlib.util
spec=importlib.util.spec_from_file_location('hidden',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
worker=r'''from pathlib import Path
import ctypes,datetime,gc,hashlib,html,json,os,shutil,sys,threading,time,traceback,uuid
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);O=B/'jobs'/q['job_id'];log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log;sys.path.insert(0,str(A));os.environ.update(MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.lt_decision_reports import render_lt_decisions
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
errors=[];stop=threading.Event();started=time.monotonic()
def guard():
 if errors:raise RuntimeError(repr(errors))
 if time.monotonic()-started>14000:raise RuntimeError('gallery_wall_budget')
 if(C/'cancel.request').exists():raise RuntimeError('gallery_cancel_requested')
 if shutil.disk_usage(B).free<32*1024**3:raise RuntimeError('gallery_disk_floor')
 total=0
 for folder,dirs,names in os.walk(O):
  for name in names:
   try:total+=(Path(folder)/name).stat().st_size
   except FileNotFoundError:pass
 if total>8*1024**3:raise RuntimeError('gallery_output_budget')
def watch():
 while not stop.wait(20):
  try:guard()
  except BaseException as e:errors.append(dict(type=type(e).__name__,reason=repr(e)));write(C/'watchdog-failure.json',dict(errors=errors));import _thread;_thread.interrupt_main();return
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerAllPatternsGallery-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=64;limits.job_memory=6*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));handle=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(handle)))
 finally:k.CloseHandle(handle)
 arc=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];catalogue=arc/q['catalogue_relative'];cr=file_record(catalogue);assert cr['sha256']==q['catalogue_sha256'];cat=load(catalogue);source=B/'controls'/q['source_matrix'];assert not live(api,k,load(source/'owner.json'));decl=load(source/'request.json');assert load(source/'terminal.json')['completed_cases']==33 and len(decl['studies'])==33;assert shutil.disk_usage(B).free>40*1024**3;before=_source_snapshot(A,q['actor_commit']);O.mkdir();thread=threading.Thread(target=watch,daemon=True);thread.start();write(O/'plotting-runtime.json',plotting_runtime());bundle_record=file_record(resolve(cat['bundle'],arc));cases=[]
 for item in decl['studies']:
  name=item['name'];cases.append(dict(id=name,scale_group='classic-ns-gen-frozen33',title_mode='pattern',context_title='Classic · число синапсов · фиксированная модель · '+name,native_directory=str(B/'jobs'/(q['source_matrix']+'-'+name)/'native'),bundle=bundle_record,primary=cat['primary'],primary_member_prefix='conditions/'+name+'/native',source_catalog=dict(relative_path=q['catalogue_relative'],bytes=cr['size'],sha256=cr['sha256'])))
 write(O/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=cases));prepared=prepare(O/'gallery-plan.json',O/'prepared');assert prepared['observations']==283;r=render(O/'prepared/sources.json',O/'figures');assert len(r['figures'])==283;sections=[]
 for index,case in enumerate(cases):
  native=Path(case['native_directory']);spec,observations=load_physical_model_data_evaluation(native/'evaluation.json');metrics=load(O/'prepared/audits'/(case['id']+'.json'))['metrics'];dest=O/('LT-'+case['id']);dest.mkdir();lr=render_lt_decisions(spec,observations,metrics['effective_threshold'],dest,include_native_tiles=False,context_label='Classic; Ns; '+case['id']);assert lr['all_declared_trials_rendered']and lr['all_observations_complete']and not lr['native_observations_changed'];write(O/('LT-'+case['id']+'.json'),lr)
  for row in lr['trials']:
   view=next(v for v in row['views']if v['view']=='overview');png=next(n for n in view['files']if n.endswith('.png'));sections.append('<section><h2>'+html.escape(case['id']+' · '+row['sample_id'])+'</h2><div class="canvas"><img loading="lazy" src="'+dest.name+'/'+row['folder']+'/'+png+'"></div></section>')
  (C/'progress.json').write_text(json.dumps(dict(phase='LT-figures',completed_conditions=index+1,declared_conditions=33,full_soma_trials=283))+chr(10),'utf8');gc.collect();guard()
 (O/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Classic/Ns: все33 условия</title><style>body{font:16px system-ui;margin:24px}.canvas{overflow-x:auto}img{width:1920px;max-width:none}section{border-top:1px solid #ccd}</style><h1>Classic/Ns:283 полных отклика</h1><p>Фиксированные модель и порог;32 сочетания порядка, интервала и сброса, плюс26 новых отвлекающих паттернов с исходным target. Первичные данные проверены по внешнему архиву. Рисунки не используются для подсчёта реакций.</p><p><a href="figures/index.html">Все участки сомы и реальные входные импульсы для283 проб</a></p>'+''.join(sections),'utf8');assert _source_snapshot(A,q['actor_commit'])==before and file_record(catalogue)==cr;guard();write(C/'terminal.json',dict(execution='completed',local_cache=str(O/'index.html'),source_catalogue=cr,full_soma_trials=283,LT_trials=283,manual_visual_QA_pending=True,shared_readable_cache_pending=True,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,new_native_model_calls=0));traceback.print_exc();raise
finally:
 stop.set()
 if 'thread'in globals():thread.join(25)
'''
j='classic-nsgen-all33-Soma-LT-gallery-win8-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();ast.parse(worker,feature_version=(3,13));(D/'worker.py').write_text(worker,'utf8');q=dict(job_id=j,base='D:/Projects/TimeLearnerWorker',actor='D:/Projects/TimeLearnerWorker/source-large-observation-calibration-20261130',actor_commit='5b9d6405bd10276372cd9dabb48be0ba950c0de0',source_matrix='classic-nsgen-robustness-win8-20261130',catalogue_relative='experiments/2026-11-30/ClassicNsGen-32-cadence-and-new-foils-Win8-primary-20261130.json',catalogue_sha256='a55f56c0cb7890e450900111c0f1d7acbcfaad339a7cf6959a2ae88c4c0b547c',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(h.hidden_dispatch('8',q['base'],j,D,q['actor'],'C:/Python313/python.exe'))
