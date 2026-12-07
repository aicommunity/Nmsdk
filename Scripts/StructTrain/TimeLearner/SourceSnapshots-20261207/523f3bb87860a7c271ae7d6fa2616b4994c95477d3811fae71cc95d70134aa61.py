from pathlib import Path
import os,sys,json,datetime,hashlib,time,shutil,threading,traceback,gc
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,arc=map(Path,[q[k]for k in ['base','actor','archive']]);O=B/'readbacks'/q['job_id'];after=B/'readbacks'/q['after_job'];begun=time.monotonic()
def load(p):return json.loads(Path(p).read_bytes())
def require(v,why):
 if not v:raise RuntimeError(why)
while not(after/'terminal.json').is_file()and not(after/'failure.json').is_file():
 require(time.monotonic()-begun<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'retained_measurements_predecessor_wait');time.sleep(5)
sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.composite_package_evidence import audit_composite_package
from Scripts.StructTrain.TimeLearner.composite_primary import filesystem_primary_resolver
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)['file']
require(file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists(),'fresh_retained_measurements_audit_required');require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'archive_marker_changed');before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');ap=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3')
while pool.inspect()['reserved']['slots']:
 require(time.monotonic()-begun<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'retained_measurements_real_slot_wait');time.sleep(5)
require(shutil.disk_usage(B).free>=32*1024**3+q['maximum_local_bytes']and shutil.disk_usage(arc).free>=8*1024**3+q['maximum_archive_bytes'],'retained_measurements_disk_admission');S=Path(q['source_native']);lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(S.parent,'read'),(arc,'read'),(O,'write')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=14*1024**3,disk_bytes=q['maximum_local_bytes']));al=None;stop=threading.Event();errors=[];started=time.monotonic();lock=threading.Lock()
try:
 al=ap.reserve(q['job_id']+'-proof',[dict(path=str(arc),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_archive_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  require(not errors,'retained_measurements_watchdog_failed:'+repr(errors));require(not(C/'cancel.request').exists()and time.monotonic()-started<18000,'retained_measurements_time_or_cancel');require(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=q['maximum_local_bytes'],'retained_measurements_output_bound');require(shutil.disk_usage(arc).free>=8*1024**3,'archive_floor')
  with lock:pool.heartbeat(lease['token'],ttl_seconds=1200);ap.heartbeat(al['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
 t=threading.Thread(target=watch,daemon=True);t.start();require(inspect(S.parent/'process/contained')['all_processes_closed']and not(S/'execution.json').exists(),'original_timeout_scope_changed');cat=arc/q['source_catalogue']['relative_path'];require(file_record(cat)['sha256']==q['source_catalogue']['sha256'],'original_catalogue_changed');receipt=load(cat);require(receipt['original_execution']=='timeout'and receipt['execution_document_missing']and receipt['original_runtime_provenance']=='incomplete_loaded_files','original_status_changed');resolve(receipt['bundle'],arc);resolve(receipt['primary'],arc);source=S/'train_stopped_state.json';source_record=file_record(source);require(source_record==receipt['physical_projection']['source'],'retained_raw_package_changed');package=load(source);require(package['kind']=='timelearner_stopped_state'and package['schema_version']==8 and package['sha256']==digest({k:v for k,v in package.items()if k!='sha256'}),'raw_terminal_package_digest_or_role');history=package['historical_state'];require(history['schema_version']in(5,6,7),'retained_composite_history_schema');audit=audit_composite_package(history,None);require(audit['package_digest_verified']and audit['summary_checked']is False,'retained_historical_audit_scope_changed');summary={k:audit[k]for k in ['auditor_version','package_schema_version','package_digest_verified','model_revision','training_outcome','logical_groups','native_probes','sampled_frames','primary_bytes','source_origin','summary_checked','search_history_retained','certificate_consistent','exact','mathematical_exact']if k in audit};write(O/'historical-measurement-audit.json',dict(historical_package=summary,raw_package_source=source_record,raw_terminal_package_sha256=package['sha256'],raw_terminal_declared_training_outcome=package['training_outcome'],actual_terminal_model_revision=package['model_revision'],original_execution='timeout',original_execution_document_present=False,original_training_outcome_not_promoted=True,full_terminal_package_audited=False,terminal_selection_or_final_summary_not_audited=True,missing_summary_not_synthesized=True,external_materialized_mirrors_verified=False,only_original_embedded_primary_bytes_audited=True,source_runtime_not_reattested=True,training_certificate_transferred=False,full_history_control_summary_not_verified=True,new_Native_calls=0,scientific_verdict=None));del audit,history,package;gc.collect();require(file_record(source)==source_record and _source_snapshot(A,q['actor_commit'])==before,'retained_source_changed');guard();files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py','reader/historical-measurement-audit.json':O/'historical-measurement-audit.json'};body=create_native_bundle(files,O/'proof-bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);require((O/'proof-bundle/bundle.json').stat().st_size+(O/'proof-bundle/primary.tar.xz').stat().st_size<=q['maximum_archive_bytes'],'retained_proof_bound');report=dict(kind='timelearner_retained_composite_measurements_scoped_audit',schema_version=1,bundle=store(O/'proof-bundle/bundle.json',arc),primary=store(O/'proof-bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogue=q['source_catalogue'],historical_package=summary,full_terminal_package_audited=False,external_materialized_mirrors_verified=False,only_original_embedded_primary_bytes_audited=True,original_training_outcome_not_promoted=True,source_runtime_not_reattested=True,training_certificate_transferred=False,new_Native_calls=0,scientific_verdict=None);cr=write(arc/'experiments/2026-12-01'/(q['job_id']+'.json'),report,arc);write(O/'terminal.json',dict(execution='completed',catalogue=cr,receipt=report,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 if O.exists():write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),original_source_and_unknown_status_retained=True,new_Native_calls=0))
 raise
finally:
 stop.set()
 if 't'in globals():t.join(15)
 if al:ap.release(al['token'],note='Scoped retained historical measurement audit ended; no full Train attestation.')
 pool.release(lease['token'],note='Scoped retained historical measurement audit ended; no Native execution.')
