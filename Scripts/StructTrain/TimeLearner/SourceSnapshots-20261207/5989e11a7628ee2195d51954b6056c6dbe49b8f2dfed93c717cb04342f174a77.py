from pathlib import Path
import datetime,gc,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A));arc=Path(q['archive']);os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES,create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()
assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256']
assert shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes']
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(arc,'read'),(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=q['maximum_output_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);started=time.monotonic();stop=threading.Event();errors=[];lock=threading.Lock()
def guard():
 if errors:raise RuntimeError('reader_watchdog_previously_failed:'+repr(errors))
 if time.monotonic()-started>18000:raise RuntimeError('reader_wall_budget')
 if(C/'cancel.request').exists():raise RuntimeError('reader_cancel_requested')
 if shutil.disk_usage(B).free<q['minimum_free_bytes']:raise RuntimeError('reader_disk_floor')
 if _allocated_output_bytes(O)>q['maximum_output_bytes']:raise RuntimeError('reader_output_budget')
 with lock:pool.heartbeat(lease['token'],ttl_seconds=900)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:
   errors.append(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc()));write(O/'watchdog-failure.json',errors[-1]);import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 restorations={};catalogues={}
 for role,item in q['catalogues'].items():
  p=arc/item['relative'];record=file_record(p);assert record['sha256']==item['sha256'];cat=load(p);catalogues[role]=dict(record=record,receipt=cat);packet=O/('packet-'+role);packet.mkdir();shutil.copyfile(resolve(cat['bundle'],arc),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',cat['primary']);proof=restore_native_bundle(packet/'bundle.json',O/('restored-'+role),compatibility=RETAIN_ALIASES);assert proof['archive_members_verified']==cat['members'];restorations[role]=proof;write(O/('restoration-'+role+'.json'),proof);guard()
 R=O/'restored-figures/report';figures=[]
 for group,expected in [('cadence',256),('new-foils',27)]:
  folder=R/('figures-'+group);manifest=load(folder/'manifest.json');assert manifest['kind']=='timelearner_scientific_trial_figures'and manifest['schema_version']==1 and len(manifest['figures'])==expected and manifest['visually_reviewed']is False
  for row in manifest['figures']:
   assert row['complete_heading_within_image']and row['data_rescaled']is False and row['positive_full_view']['full_observation_window']and row['positive_full_view']['late_positive_lobes_retained']
   for rec in row['files']+row['positive_full_view']['files']:
    p=folder/rec['name'];assert p.is_relative_to(folder);r=file_record(p);assert r['size']==rec['bytes']and r['sha256']==rec['sha256']
  figures.extend(manifest['figures'])
 soma_ids={r['trial_id']for r in figures};assert len(soma_ids)==len(figures)==283;lt=[];reports=list(R.glob('LT-*.json'));assert len(reports)==33
 for p in reports:
  report=load(p);assert report['all_declared_trials_rendered']and report['all_observations_complete']and report['native_observations_changed']is False and report['visual_acceptance_complete']is False
  for row in report['trials']:
   assert row['observation_complete']and row['observation_valid'];folder=R/p.stem/row['folder']
   for view in row['views']:
    assert view['downsampling']is False and view['png_width']>=1920
    for name in view['files']:assert(folder/name).is_file()
   lt.append(row['trial_id'])
 assert len(lt)==283 and len(set(lt))==283 and set(lt)==soma_ids
 from html.parser import HTMLParser
 from urllib.parse import urlsplit,unquote
 class Links(HTMLParser):
  def __init__(self):super().__init__();self.links=[]
  def handle_starttag(self,tag,attrs):
   for key,value in attrs:
    if key in ['href','src']and value:self.links.append(value)
 checked=0
 for p in R.rglob('*.html'):
  parser=Links();parser.feed(p.read_text('utf8'))
  for raw in parser.links:
   link=urlsplit(raw)
   if link.scheme or link.netloc or not link.path:continue
   target=(p.parent/unquote(link.path)).resolve(strict=True);assert target.is_relative_to(R.resolve());checked+=1
 guard();assert _source_snapshot(A,q['actor_commit'])==before;report=dict(kind='timelearner_Win8_all33_temporal_report_independent_reader',schema_version=1,source_catalogues=catalogues,restorations=restorations,Soma_trials=283,LT_trials=283,conditions=33,HTML_local_links_verified=checked,all_figure_file_records_verified=True,all_observation_ID_sets_match=True,manual_visual_QA_complete=False,classification_recomputed=False,new_native_model_calls=0,scientific_verdict=None);write(O/'report.json',report);files={'reader/report.json':O/'report.json','producer/request.json':C/'request.json','producer/worker.py':C/'worker.py','reader/restoration-figures.json':O/'restoration-figures.json'};body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind=report['kind'],schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogue=catalogues['figures']['record'],archive_members_verified=restorations['figures']['archive_members_verified'],Soma_trials=283,LT_trials=283,HTML_local_links_verified=checked,manual_visual_QA_complete=False,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(receipt,ensure_ascii=False,indent=2,allow_nan=False)+chr(10)).encode('utf8');friendly.write_bytes(raw);previous=None
 for attempt in range(6):
  try:
   record=file_record(friendly);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest()
   if record==previous:break
   previous=record
  except(OSError,RuntimeError,ValueError):previous=None
  time.sleep(2)
 else:raise RuntimeError('owned_reader_catalogue_not_settled')
 write(O/'terminal.json',dict(execution='completed',catalogue=record,receipt=receipt,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,no_Native_retry=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Independent closed archive/model response reader; no Native calls.')
