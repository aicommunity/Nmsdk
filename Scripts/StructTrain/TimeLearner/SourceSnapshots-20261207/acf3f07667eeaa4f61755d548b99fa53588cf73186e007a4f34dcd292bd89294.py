from pathlib import Path
import datetime,gc,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,arc=map(Path,[q[k]for k in ['base','actor','archive']]);O=B/'readbacks'/q['job_id'];S=B/'readbacks'/q['source_job'];SC=B/'requests'/q['source_job'];sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file

def load(p):return json.loads(Path(p).read_bytes())
def require(v,why):
 if not v:raise RuntimeError(why)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)['file']
require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists(),'timeout_archive_worker_or_output_changed');require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'timeout_archive_marker');source_failure=file_record(S/'failure.json');require(source_failure['sha256']==q['source_failure_sha256'],'source_failure_changed');process=load(S/'train/process-result.json');require(process['execution']=='timeout'and process['all_processes_closed']and process['runtime_provenance']=='incomplete_loaded_files','source_timeout_scope_changed');closure=inspect(S/'train/process/contained');require(closure['all_processes_closed'],'source_native_group_live');require(not(S/'train/native/execution.json').exists(),'missing_original_execution_was_replaced');before=_source_snapshot(A,q['actor_commit']);SDK=Path(q['sdk']);sc=source_closure(SDK);runtime=Path(q['runtime']);rt=load(runtime);require(file_record(runtime)['sha256']==q['runtime_sha256']and sc==rt['source_closure'],'original_declared_SDK_or_runtime_changed');require(shutil.disk_usage(B).free>=32*1024**3+q['maximum_output_bytes']and shutil.disk_usage(arc).free>=8*1024**3+q['maximum_archive_bytes'],'timeout_archive_disk_admission')
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(SDK,'read'),(S,'read'),(SC,'read'),(C,'read'),(O,'write'),(arc,'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=q['maximum_output_bytes']));ap=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3');al=ap.reserve(q['job_id']+'-primary',[dict(path=str(arc),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_archive_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));stop=threading.Event();errors=[];started=time.monotonic();lock=threading.Lock()
def guard():
 require(not errors,'timeout_archive_watchdog_failed:'+repr(errors));require(time.monotonic()-started<18000 and not(C/'cancel.request').exists(),'timeout_archive_time_or_cancel');require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=q['maximum_output_bytes'],'timeout_archive_local_disk_bound');require(shutil.disk_usage(arc).free>=8*1024**3,'timeout_archive_shared_disk_floor')
 with lock:pool.heartbeat(lease['token'],ttl_seconds=1200);ap.heartbeat(al['token'],ttl_seconds=1200)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
t=threading.Thread(target=watch,daemon=True);t.start()
try:
 write(O/'source-execution-status.json',dict(original_execution='timeout',wall_seconds=process['wall_seconds'],original_runtime_provenance=process['runtime_provenance'],mapping_error=process.get('mapping_error'),source_failure=source_failure,source_process_result=file_record(S/'train/process-result.json'),original_execution_document_present=False,group_closure=closure,training_completed_unknown=True,scientific_verdict=None,no_new_native_calls=True));p=S/'train/native/train_stopped_state.json';record=file_record(p);require(record['size']==890535705,'actual_stopped_package_size_changed');projection=project_file(p,O/'actual-stopped-solo-DATA.json',expected_bytes=record['size'],expected_sha256=record['sha256'],maximum_source_bytes=2*1024**3,maximum_output_bytes=128*1024**2);write(O/'physical-projection.json',projection);gc.collect();guard()
 files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json'}
 for prefix,root in [('failed-source',S),('source-controls',SC),('SDK-source',SDK),('analysis-source',A)]:
  for directory,dirs,names in os.walk(root,followlinks=False):
   dirs[:]=sorted(d for d in dirs if d!='.git');require(not any((Path(directory)/d).is_symlink()for d in dirs),'source_directory_alias')
   for name in sorted(names):
    if name=='.git':continue
    f=Path(directory)/name
    if f.is_symlink():require(f.parent.name=='EventsLog'and f.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL']and f.resolve(strict=True).parent==f.parent,'unexpected_source_file_alias')
    files[prefix+'/'+f.relative_to(root).as_posix()]=f
 files['declared-runtime/runtime.json']=runtime
 for rec in [rt['executable'],rt['app_ini'],rt['compiler'],*rt['resolved_libraries']]:
  f=Path(rec['path']);actual=file_record(f);require(all(actual[k]==rec[k]for k in ['size','sha256']),'declared_runtime_bytes_changed');files['declared-runtime/files/'+rec['sha256']+'/'+f.name]=f
 for phase in ['preflight','train']:
  f=S/phase/'process/loaded-files.json'
  if f.is_file():
   for rec in load(f):
    actual=file_record(Path(rec['path']));require(all(actual[k]==rec[k]for k in ['size','sha256']),'retained_loaded_file_changed');files['retained-capture-files/'+rec['sha256']+'/'+Path(rec['path']).name]=Path(rec['path'])
 bundle=O/'source-controls.bundle';subprocess.run(['git','-C',str(SC),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True,timeout=120);files['control-Git/source-controls.bundle']=bundle
 for f in O.glob('*.json'):files['recovery/'+f.name]=f
 require(sum(f.stat().st_size for f in files.values())<=q['maximum_expanded_bytes'],'timeout_archive_expanded_bound');body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);require(file_record(S/'failure.json')==source_failure and file_record(p)==record and _source_snapshot(A,q['actor_commit'])==before and source_closure(SDK)==sc,'source_changed_during_preservation');require((O/'bundle/bundle.json').stat().st_size+(O/'bundle/primary.tar.xz').stat().st_size<=q['maximum_archive_bytes'],'timeout_archive_compressed_bound');guard();receipt=dict(kind='timelearner_Branch_Rs_candidate24_timeout_retained_primary',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_job=q['source_job'],source_control_commit=q['source_control_commit'],original_execution='timeout',wall_seconds=process['wall_seconds'],original_runtime_provenance='incomplete_loaded_files',execution_document_missing=True,declared_runtime_and_SDK_sources_retained=True,retained_loaded_file_capture_not_promoted=True,source_group_reobserved_closed=True,physical_projection=projection,physical_projection_full_training_history_checked=False,training_certificate_transferred=False,independent_restore_pending=True,new_Train=False,new_Native_calls=0,classification_performed=False,scientific_verdict=None);cr=write(arc/'experiments/2026-12-01'/(q['job_id']+'.json'),receipt,arc);write(O/'terminal.json',dict(execution='completed',catalogue=cr,receipt=receipt,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),source_data_retained=True,new_Train=False,no_automatic_retry=True));raise
finally:
 stop.set();t.join(15);pool.release(lease['token'],note='Preservation of closed timed-out source ended. No simulator executed.');ap.release(al['token'],note='Canonical primary publication attempt ended; sources retained unchanged.')
