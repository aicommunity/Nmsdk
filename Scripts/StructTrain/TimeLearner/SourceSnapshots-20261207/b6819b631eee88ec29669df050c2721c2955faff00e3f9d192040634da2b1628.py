from pathlib import Path
import hashlib,html,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
q=json.loads(Path(sys.argv[1]).read_bytes());b=Path('/home/user/Nmsdk-experiments');c=b/'requests'/q['job_id'];out=b/'readbacks'/q['job_id']
assert not out.exists()and Path(sys.argv[1]).resolve(strict=True)==c/'request.json'
assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
assert group.name==q['unit']+'.service'and(group/'memory.max').read_text().strip()==str(4*1024**3)
os.environ.update(NMSDK_STRUCTTRAIN_ARCHIVE_ROOT='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',MPLCONFIGDIR=str(out/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
sys.path[:0]=[q['matplotlib_libs'],q['actor']]
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.lt_decision_reports import render_lt_decisions
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
registry=Reservations.open_existing(b/'resource-reservations.sqlite3')
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(c,'read'),(Path(q['actor']),'read'),(Path(q['source_gallery']),'read'),(Path(q['matplotlib_libs']),'read'),(out,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=512*1024**2))
out.mkdir();write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],unit=q['unit'],control_group=str(group),boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
write(out/'reservation.json',lease);before=_source_snapshot(Path(q['actor']),q['actor_commit']);write(out/'source-before.json',before)
stop=threading.Event();errors=[];begun=time.monotonic();cache_lease=None
def guard():
 assert not errors and time.monotonic()-begun<7200 and not(c/'cancel.request').exists()
 assert shutil.disk_usage(b).free>=16*1024**3 and _allocated_output_bytes(out)<=512*1024**2
 registry.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 source=Path(q['source_gallery']);prepared=prepare(source/'gallery-plan.json',out/'prepared');assert prepared['observations']==8
 audit=load(out/'prepared/audits/elder-classic-rs-frozen.json');metrics=audit['metrics']
 assert audit['frozen_model_verified']and metrics['validity']=='valid'and all(metrics['pooled_counts'][k]==v for k,v in dict(TP=1,FP=1,FN=0,TN=6).items())
 spec,obs=load_physical_model_data_evaluation(source/'restored/Data2/frozen-test/native/evaluation.json');assert len(obs)==8
 (out/'views').mkdir();report=render_lt_decisions(spec,obs,metrics['effective_threshold'],out/'views',include_native_tiles=False,context_label='Classic; actual frozen DATA; Same-Matrix; TP1 / FP1 / TN6')
 assert report['all_declared_trials_rendered']and report['all_observations_complete']and not report['native_observations_changed']
 report.update(counts=metrics['pooled_counts'],source_Train_outcome='budget_exhausted',training_certificate_transferred=False,protocol='historical_same_matrix',new_model_calls=0)
 write(out/'report.json',report);write(out/'plotting-runtime.json',plotting_runtime());guard()
 by_id={r['trial_id']:r for r in metrics['trials']};sections=[]
 for trial in report['trials']:
  views=[]
  for v in trial['views']:
   png=next(n for n in v['files']if n.endswith('.png'));rel='views/'+trial['folder']+'/'+png
   views.append('<figure><div class="canvas"><img src="'+html.escape(rel,quote=True)+'" width="1920" height="960" loading="lazy"></div><figcaption>'+html.escape(v['view'])+'</figcaption></figure>')
  sections.append('<section><h2>'+html.escape(trial['sample_id']+' — '+by_id[trial['trial_id']]['classification'])+'</h2>'+''.join(views)+'</section>')
 text='<!doctype html><html lang="ru"><meta charset="utf-8"><title>Classic: зарегистрированный сигнал решения LT</title><style>body{margin:24px;font:16px system-ui;color:#223}section{border-top:1px solid #ccd}.canvas{overflow-x:auto}img{max-width:none;width:1920px;height:960px}figure{margin:16px 0}pre{white-space:pre-wrap}</style><h1>Сигнал решения LT и фактический порог</h1><p>Во всех восьми пробах показаны зарегистрированный LTZone.Potential, действующий порог, реальные входные импульсы и события спайка. Все отсчёты сохранены; увеличение доступно горизонтальной прокруткой. Счётчики взяты из проверенных наблюдений. Исход обучения budget_exhausted; Same-Matrix, независимая оценка и сходимость не заявляются.</p><pre>'+html.escape(json.dumps(dict(counts=metrics['pooled_counts'],threshold=metrics['effective_threshold'],model_revision=spec['model_revision']),ensure_ascii=False,indent=2))+'</pre>'+''.join(sections)+'</html>'
 (out/'index.html').write_text(text,encoding='utf8')
 after=_source_snapshot(Path(q['actor']),q['actor_commit']);assert after==before;write(out/'source-after.json',after)
 data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');assert load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3'
 cache=data/'cache/timelearner'/q['job_id'];assert not cache.exists()
 volume=Reservations.open_existing(b/'resource-reservations-disk2tb.sqlite3');cache_lease=volume.reserve(q['job_id']+'-cache',[dict(path=str(cache),access='write')],ttl_seconds=600,demands=dict(disk_bytes=256*1024**2))
 cache.mkdir();names=['prepared','views','report.json','index.html','plotting-runtime.json']
 for n in names:
  p=out/n;shutil.copytree(p,cache/n)if p.is_dir()else shutil.copyfile(p,cache/n)
 expected={p.relative_to(out).as_posix():file_record(p)for n in names for p in((out/n).rglob('*')if(out/n).is_dir()else[out/n])if p.is_file()}
 assert sum(r['size']for r in expected.values())<256*1024**2
 settling=[];previous=None
 for attempt in range(6):
  try:
   actual={n:file_record(cache/n)for n in expected};assert all(actual[n]['size']==r['size']and actual[n]['sha256']==r['sha256']for n,r in expected.items())
   if previous==actual:break
   previous=actual
  except BaseException as error:settling.append(dict(attempt=attempt,reason=str(error)));previous=None
  time.sleep(2)
 else:raise AssertionError('derived_cache_stable_readback_not_verified')
 write(out/'cache-readback.json',dict(files=actual,bounded_cache_metadata_settling=settling,two_complete_stable_readbacks=True))
 assert _source_snapshot(Path(q['actor']),q['actor_commit'])==before;guard()
 write(out/'terminal.json',dict(execution='completed',observations=8,all_LT_views_rendered=True,threshold=metrics['effective_threshold'],counts=metrics['pooled_counts'],cache=str(cache),html_viewer=str(cache/'index.html'),cache_files=len(actual),cache_bytes=sum(r['size']for r in actual.values()),source_unchanged=True,new_model_calls=0,visual_acceptance_complete=False,scientific_verdict=None))
 volume.release(cache_lease['token'],note='Derived LT gallery byte-identical to audited local sources after two stable complete readbacks; primary archive unchanged.');cache_lease=None
except BaseException as error:
 write(out/'failure.json',dict(reason=str(error),traceback=traceback.format_exc(),new_model_calls=0,no_model_retry=True));raise
finally:
 stop.set();thread.join(15);registry.release(lease['token'],note='Read-only primary audit and LT plotting closed; no model processes started.')
