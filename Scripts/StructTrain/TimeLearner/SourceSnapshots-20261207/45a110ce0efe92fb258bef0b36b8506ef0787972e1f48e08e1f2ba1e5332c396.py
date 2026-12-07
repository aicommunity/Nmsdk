from pathlib import Path
import os,sys,json,datetime,hashlib,subprocess,shutil,time,threading,traceback,gc
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,arc,S,SC=map(Path,[q[k]for k in ['base','actor','archive','source_directory','source_controls']]);O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
def load(p):return json.loads(Path(p).read_bytes())
def require(v,why):
 if not v:raise RuntimeError(why)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)['file']
def tree(files,prefix,root):
 root=Path(root).resolve(strict=True)
 for directory,dirs,names in os.walk(root,followlinks=False):
  dirs[:]=sorted(d for d in dirs if d!='.git');require(not any((Path(directory)/d).is_symlink()for d in dirs),'source_directory_alias')
  for name in sorted(names):
   if name=='.git':continue
   p=Path(directory)/name
   if p.is_symlink():require(p.parent.name=='EventsLog'and p.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL']and p.resolve(strict=True).parent==p.parent,'unexpected_source_file_alias')
   files[prefix+'/'+p.relative_to(root).as_posix()]=p
require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists(),'fresh_panel_publication_required');require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'archive_marker_changed');before=_source_snapshot(A,q['actor_commit']);begun=time.monotonic()
while not(S/'terminal.json').is_file():
 require(not(S/'failure.json').exists()and not(C/'cancel.request').exists()and time.monotonic()-begun<q['maximum_wait_seconds'],'panel_source_failed_or_wait_ended');time.sleep(5)
source=load(S/'terminal.json');require(source['execution']=='completed'and inspect(S/'holdout/process/contained')['all_processes_closed']and source['model_revision']==q['expected_model_revision']and source['threshold']==q['expected_threshold'],'completed_fixed_panel_required')
if q.get('after_job'):
 after=B/'readbacks'/q['after_job']
 while not(after/'terminal.json').is_file()and not(after/'failure.json').is_file():
  require(not(C/'cancel.request').exists()and time.monotonic()-begun<q['maximum_wait_seconds'],'panel_publication_predecessor_wait');time.sleep(5)
pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
while pool.inspect()['reserved']['slots']:
 require(not(C/'cancel.request').exists()and time.monotonic()-begun<q['maximum_wait_seconds'],'panel_publication_real_slot_wait');time.sleep(5)
same=B.stat().st_dev==arc.stat().st_dev;require(same==q['archive_on_same_filesystem'],'archive_filesystem_role_changed');disk=q['maximum_local_bytes']+(q['maximum_archive_bytes']if same else 0);require(shutil.disk_usage(B).free>=q['minimum_free_bytes']+disk and shutil.disk_usage(arc).free>=8*1024**3+q['maximum_archive_bytes'],'panel_publication_disk_admission');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(SC,'read'),(S,'read'),(O,'write'),(arc,'write'if same else'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=disk));ap=None;al=None;stop=threading.Event();errors=[];started=time.monotonic();lock=threading.Lock()
try:
 if not same:ap=Reservations.open_existing(B/q['archive_registry']);al=ap.reserve(q['job_id']+'-primary',[dict(path=str(arc),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_archive_bytes']))
 O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  require(not errors,'panel_publication_watchdog_failed:'+repr(errors));require(not(C/'cancel.request').exists()and time.monotonic()-started<18000,'panel_publication_time_or_cancel');require(shutil.disk_usage(B).free>=q['minimum_free_bytes']and _allocated_output_bytes(O)<=q['maximum_local_bytes'],'panel_publication_local_bound');require(shutil.disk_usage(arc).free>=8*1024**3,'archive_floor')
  with lock:
   pool.heartbeat(lease['token'],ttl_seconds=1200)
   if al:ap.heartbeat(al['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
 t=threading.Thread(target=watch,daemon=True);t.start();require(subprocess.check_output(['git','-C',str(SC),'rev-parse','HEAD'],text=True).strip()==q['source_control_commit'],'source_control_changed');dep=arc/q['source_model_catalogue']['relative_path'];dr=file_record(dep);require(dr['sha256']==q['source_model_catalogue']['sha256'],'original_model_catalogue_changed');dc=load(dep);resolve(dc['bundle'],arc);resolve(dc['primary'],arc);proof=audit_run_manifest(S/'holdout/run-manifest.json');manifest=load(S/'holdout/run-manifest.json');require(proof['run_evidence_consistent']and manifest['execution']=='completed'and manifest['validity']=='valid'and manifest['analysis']['frozen_model_verified']and len(manifest['analysis']['metrics']['trials'])==8 and manifest['analysis']['metrics']['pooled_counts']==source['counts'],'all_eight_frozen_primary_required');design=load(S/'design.json');require(design['target_position']==5 and design['new_foil_trials']==7 and design['matched_total_interval_ticks']==960 and design['original_positive_is_repeated_control']and design['source_Train_outcome']==q['original_training_outcome'],'fixed_panel_scope_changed');write(O/'production-manifest-audit.json',proof);write(O/'model-source-dependency.json',dict(catalogue=dr,original_training_outcome=q['original_training_outcome'],original_status_not_promoted=True,old_primary_not_recompressed=True));files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for prefix,root in [('source-panel',S),('source-controls',SC),('analysis-source',A)]:tree(files,prefix,root)
 for rec in load(S/'holdout/process/loaded-files.json'):
  p=Path(rec['path']);actual=file_record(p);require(all(actual[k]==rec[k]for k in ['size','sha256']),'captured_runtime_changed');files['captured-runtime/'+rec['sha256']+'/'+p.name]=p
 for prefix,root in [('source',SC),('publication',C)]:
  bundle=O/(prefix+'-controls.bundle');subprocess.run(['git','-C',str(root),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True,timeout=180);files['control-Git/'+bundle.name]=bundle
 for p in O.glob('*.json'):files['publication/'+p.name]=p
 require(sum(p.stat().st_size for p in files.values())<=q['maximum_expanded_bytes'],'panel_publication_expanded_bound');body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);require((O/'bundle/bundle.json').stat().st_size+(O/'bundle/primary.tar.xz').stat().st_size<=q['maximum_archive_bytes'],'panel_publication_compressed_bound');require(_source_snapshot(A,q['actor_commit'])==before,'analysis_source_changed');guard();receipt=dict(kind='timelearner_frozen_predeclared_M4_480ms_panel_primary',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_job=S.name,source_control_commit=q['source_control_commit'],source_model_catalogue=q['source_model_catalogue'],original_training_outcome=q['original_training_outcome'],original_status_not_promoted=True,model_revision=q['expected_model_revision'],threshold=q['expected_threshold'],counts=source['counts'],protocol_sha256=source['protocol_sha256'],condition_fingerprint=source['condition_fingerprint'],native_directory_prefix='source-panel/holdout/native',complete_observations=8,new_negative_patterns=7,target_position=5,repeated_target_response_preserved=source['repeated_target_response_preserved'],new_Train=False,new_threshold_selection=False,new_positive_class_assessed=False,global_statistical_independence_claimed=False,new_Native_calls=0,all_native_groups_closed=True,independent_reader_pending=True,visual_QA_pending=True,scientific_verdict=None);cat=write(arc/'experiments/2026-12-01'/(q['job_id']+'.json'),receipt,arc);write(O/'terminal.json',dict(execution='completed',catalogue=cat,receipt=receipt,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 if O.exists():write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),source_primary_retained=True,new_Native_calls=0))
 raise
finally:
 stop.set()
 if 't'in globals():t.join(15)
 if al:ap.release(al['token'],note='Frozen panel primary publication ended.')
 pool.release(lease['token'],note='Frozen panel primary publication ended; no simulator executed.')
