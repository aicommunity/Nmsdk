from pathlib import Path
import datetime,gc,hashlib,io,json,os,shutil,subprocess,sys,threading,time,traceback,unittest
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
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(arc,'read'),(B/'readbacks'/q['previous_reader'],'read'),(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=q['maximum_output_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);started=time.monotonic();stop=threading.Event();errors=[];lock=threading.Lock()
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
 restorations={};catalogues={};previous=B/'readbacks'/q['previous_reader'];assert load(previous/'failure.json')['no_Native_retry'];owner=load(previous/'owner.json');stat=Path('/proc')/str(owner['pid'])/'stat';assert not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X']
 for role,item in q['catalogues'].items():
  p=arc/item['relative'];record=file_record(p);assert record['sha256']==item['sha256'];cat=load(p);catalogues[role]=dict(record=record,receipt=cat);meta=load(resolve(cat['bundle'],arc));assert meta==load(previous/('packet-'+role)/'bundle.json');root=previous/('restored-'+role);seen=set()
  for folder,dirs,names in os.walk(root):
   assert all(not(Path(folder)/d).is_symlink()for d in dirs)
   for name in names:
    path=Path(folder)/name;rel=path.relative_to(root).as_posix();assert not path.is_symlink()and rel in meta['members'];r=file_record(path);expected=meta['members'][rel];assert r['size']==expected['bytes']and r['sha256']==expected['sha256'];seen.add(rel)
  assert seen==set(meta['members'])and len(seen)==cat['members'];proof=dict(kind='timelearner_closed_restoration_reverified',archive_members_verified=len(seen),source_restoration=file_record(previous/('restoration-'+role+'.json')),all_member_bytes_freshly_reverified=True,restored_directory=str(root),new_native_calls=0);restorations[role]=proof;write(O/('restoration-'+role+'.json'),proof);guard()
 source=previous/'restored-figures/report';os.environ['TIMELEARNER_TRIAL_FIGURE_REPORT']=str(source);stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_scientific_trial_source_links');result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);tests=dict(testsRun=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures),successful=result.wasSuccessful(),log=stream.getvalue(),real_archived_fixture=str(source));write(O/'source-link-tests.json',tests);assert tests['testsRun']==3 and tests['successful']and not tests['skipped'];R=O/'report';R.mkdir();source_records={}
 for folder,dirs,names in os.walk(source):
  for name in names:
   path=Path(folder)/name;relative=path.relative_to(source);destination=R/relative;destination.parent.mkdir(parents=True,exist_ok=True);assert not path.is_symlink();source_records[relative.as_posix()]=file_record(path)
   if name in ['index.html','manifest.json']:shutil.copyfile(path,destination)
   else:os.link(path,destination)
 from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import _index
 changed=[]
 for group in ['cadence','new-foils']:
  folder=R/('figures-'+group);manifest=load(folder/'manifest.json');old=load(source/('figures-'+group)/'manifest.json');manifest['html_viewer']=_index(folder,manifest['figures'],observation_root=R/('prepared-'+group));assert {k:v for k,v in manifest.items()if k!='html_viewer'}=={k:v for k,v in old.items()if k!='html_viewer'};(folder/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2,allow_nan=False)+chr(10),'utf8');changed.extend([(folder/name).relative_to(R).as_posix()for name in ['index.html','manifest.json']]);guard()
 from html.parser import HTMLParser
 from urllib.parse import urlsplit,unquote
 class Links(HTMLParser):
  def __init__(self):super().__init__();self.links=[]
  def handle_starttag(self,tag,attrs):
   self.links.extend(value for key,value in attrs if key in ['href','src']and value)
 checked=0
 for path in R.rglob('*.html'):
  parser=Links();parser.feed(path.read_text('utf8'))
  for raw in parser.links:
   link=urlsplit(raw)
   if link.scheme or link.netloc or not link.path:continue
   resolved=(path.parent/unquote(link.path)).resolve(strict=True);assert resolved.is_relative_to(R.resolve());checked+=1
 for name,record in source_records.items():
  assert file_record(source/name)==record
  if name not in changed:
   actual=file_record(R/name);assert all(actual[k]==record[k]for k in ['size','sha256'])
 assert len(changed)==4 and not errors and _source_snapshot(A,q['actor_commit'])==before;proof=dict(kind='timelearner_closed_gallery_source_link_correction',schema_version=1,source_catalogue=catalogues['figures']['record'],restoration=restorations['figures'],regression_tests=file_record(O/'source-link-tests.json'),Soma_trials=283,LT_trials=283,only_changed_files=changed,all_other_file_bytes_preserved=True,all_local_HTML_links_verified=checked,classification_recomputed=False,manual_visual_QA_complete=False,new_native_model_calls=0,source_commit=q['actor_commit'],scientific_verdict=None);write(O/'correction.json',proof);files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json','correction.json':O/'correction.json','source-link-tests.json':O/'source-link-tests.json'}
 for path in R.rglob('*'):
  if path.is_file():files['report/'+path.relative_to(R).as_posix()]=path
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind='timelearner_Win8_all33_temporal_report_source_links_corrected',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogue=catalogues['figures']['record'],source_commit=q['actor_commit'],Soma_trials=283,LT_trials=283,regression_tests=3,HTML_local_links_verified=checked,all_scientific_figure_and_observation_bytes_preserved=True,old_failed_report_preserved=True,manual_visual_QA_complete=False,independent_new_report_restore_pending=True,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(receipt,ensure_ascii=False,indent=2,allow_nan=False)+chr(10)).encode('utf8');friendly.write_bytes(raw);prior=None
 for attempt in range(6):
  try:
   record=file_record(friendly);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest()
   if record==prior:break
   prior=record
  except(OSError,RuntimeError,ValueError):prior=None
  time.sleep(2)
 else:raise RuntimeError('owned_corrected_report_catalogue_not_settled')
 write(O/'terminal.json',dict(execution='completed',catalogue=record,receipt=receipt,local_viewer=str(R/'index.html'),new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,no_Native_retry=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Independent closed archive/model response reader; no Native calls.')
