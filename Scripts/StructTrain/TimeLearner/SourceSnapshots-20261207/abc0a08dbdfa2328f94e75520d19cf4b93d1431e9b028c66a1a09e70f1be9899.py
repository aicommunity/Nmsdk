from pathlib import Path
import os,sys,json,time,subprocess,hashlib,ast,threading,traceback,unittest,io,shutil,importlib.metadata
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=B/'operators'/q['actor_directory'];data=Path(q['data']);cache=data/'cache/timelearner'/q['job_id'];source=data/q['source_relative'];sys.path.insert(0,q['existing_actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
def need(v,why):
 if not v:raise RuntimeError(why)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)['file']
need(hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']and not A.exists()and not O.exists(),'fresh_LT_gate_required');begun=time.monotonic();previous=B/'readbacks'/q['after_job']
while not(previous/'terminal.json').is_file()and not(previous/'failure.json').is_file():
 need(time.monotonic()-begun<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'LT_gate_predecessor_wait');time.sleep(5)
pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
while pool.inspect()['reserved']['slots']:
 need(time.monotonic()-begun<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'LT_gate_real_slot_wait');time.sleep(5)
need(json.loads((data/'data.root.json').read_bytes())['storage_id']==q['data_storage_id']and source.is_file()and hashlib.sha256(source.read_bytes()).hexdigest()==q['source_sha256'],'LT_gate_actual_source_changed');need(shutil.disk_usage(B).free>=33*1024**3,'LT_gate_disk_admission');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'write'),(O,'write'),(source.parent,'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=1024**3));stop=threading.Event();errors=[];volume=vl=None
try:
 O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 def watch():
  while not stop.wait(10):
   try:
    need(_allocated_output_bytes(O)+(_allocated_output_bytes(A)if A.exists()else 0)<=1024**3 and shutil.disk_usage(B).free>=32*1024**3 and not(C/'cancel.request').exists(),'LT_gate_output_or_floor');pool.heartbeat(lease['token'],ttl_seconds=1200)
    if vl:volume.heartbeat(vl['token'],ttl_seconds=1200)
   except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();projection=json.loads((C/'projection.json').read_bytes());raw=(C/'source.pack').read_bytes();need(len(raw)==projection['pack']['bytes']and hashlib.sha256(raw).hexdigest()==projection['pack']['sha256']and projection['commit']==q['actor_commit'],'LT_actor_pack_binding');A.mkdir();env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}
 def git(*args,**kw):return subprocess.check_output(['git','-C',str(A),*args],env=env,stderr=subprocess.STDOUT,**kw)
 git('init','-q');git('config','core.autocrlf','false');git('config','core.eol','lf');git('index-pack','--stdin',input=raw);(A/'.git/shallow').write_text(q['actor_commit']+'\n');git('config','core.sparseCheckout','true');(A/'.git/info/sparse-checkout').write_text(''.join('/'+n+'\n'for n in projection['prefixes']));git('checkout','-qb','codex/publication-LT-tools',q['actor_commit'])
 for name in projection['prefixes']:
  p=A/name;body=p.read_bytes();row=projection['inventory'][name];need(len(body)==row['bytes']and hashlib.sha256(body).hexdigest()==row['sha256'],'LT_actor_bytes:'+name)
  if name.endswith('.py'):ast.parse(body,feature_version=(3,10))
 libraries=O/'libraries'
 with (O/'pip.log').open('wb')as log:
  subprocess.run([sys.executable,'-B','-m','pip','install','--only-binary=:all:','--no-compile','--target',str(libraries),'matplotlib==3.10.7','numpy==2.2.6'],env={**os.environ,'PIP_CACHE_DIR':str(O/'pip-cache')},stdout=log,stderr=subprocess.STDOUT,timeout=1800,check=True)
 for name in list(sys.modules):
  if name=='Scripts'or name.startswith('Scripts.'):del sys.modules[name]
 sys.path=[str(A),str(libraries)]+[p for p in sys.path if p!=q['existing_actor']]
 os.environ.update(MPLCONFIGDIR=str(O/'mpl-config'),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TIMELEARNER_FIGURE_SOURCE_MANIFEST=str(source),TIMELEARNER_FIGURE_DECISION_THRESHOLDS=json.dumps(q['decision_thresholds']))
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
 from Scripts.StructTrain.TimeLearner.report_cache import publish
 before=_source_snapshot(A,q['actor_commit']);testroot=O/'test-tmp';testroot.mkdir();import tempfile;tempfile.tempdir=str(testroot);suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_publication_decision_figures');log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite);write(O/'tests.json',dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),log=log.getvalue(),actual_fixture=file_record(source),new_Native_calls=0));need(result.wasSuccessful()and result.testsRun==5 and not result.skipped,'recorded_LT_publication_gate_failed')
 report=O/'report';prepared=report/'prepared';prepared.mkdir(parents=True);spec=json.loads(source.read_bytes());need(len(spec['trials'])==16,'all16_actual_source_required');(prepared/'primary').mkdir();shutil.copyfile(source,prepared/'sources.json')
 for row in spec['trials']:
  reference=row['observation'];p=source.parent/reference['path'];body=p.read_bytes();need(len(body)==reference['bytes']and hashlib.sha256(body).hexdigest()==reference['sha256'],'actual_observation_changed');dest=prepared/reference['path'];need(dest.parent==prepared/'primary','source_projection_scope');dest.write_bytes(body)
 for name,options in [('soma',{}),('LT',dict(channel_source='lt_potential',decision_thresholds=q['decision_thresholds']))]:
  rendered=render(prepared/'sources.json',report/name,**options);need(len(rendered['figures'])==16 and not rendered['classification_recomputed'],'full16_render_required')
 (report/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><h1>Потенциалы сомы и сигнал решения</h1><p>Все16 исходных проб. Модели и пороги сохранены. Новых расчётов нейрона нет. Полный диапазон, положительная область и исходные отсчёты показаны раздельно.</p><p><a href="soma/index.html">Потенциалы сомы</a></p><p><a href="LT/index.html">Сигнал решения и действующий порог</a></p></html>',encoding='utf8')
 need(shutil.disk_usage(data).free>=32*1024**3+256*1024**2,'LT_cache_free_space');registry=B/'resource-reservations-publication-data2.sqlite3';volume=Reservations.open_existing(registry)if registry.exists()else Reservations(registry,capacity=dict(disk_bytes=512*1024**2),disk_root=data);vl=volume.reserve(q['job_id']+'-cache',[dict(path=str(cache),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=256*1024**2));entries=[p.relative_to(report).as_posix()for p in report.rglob('*')if p.is_file()];published=publish(report,cache,data,entries=entries,indexes=['index.html','soma/index.html','LT/index.html'],maximum_bytes=256*1024**2);need(_source_snapshot(A,q['actor_commit'])==before and not errors,'LT_actor_changed');write(O/'terminal.json',dict(execution='completed',testsRun=result.testsRun,skipped=len(result.skipped),observations=16,recorded_soma_and_LT_separate=True,new_Native_calls=0,source_manifest=file_record(source),source_previous_archive_failed=(previous/'failure.json').is_file(),cache=published,shared_viewer=str(cache/'index.html'),visual_QA_pending=True,source_training_outcomes_unchanged=True,scientific_verdict=None))
except BaseException as e:
 if O.exists():write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),source_primary_retained=True,new_Native_calls=0))
 raise
finally:
 stop.set()
 if 'thread'in globals():thread.join(15)
 if vl:volume.release(vl['token'],note='Recorded-channel publication cache operation ended.')
 pool.release(lease['token'],note='Recorded-channel figure gate ended; no Native launched.')
