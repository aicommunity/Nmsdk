from pathlib import Path
import gc,hashlib,json,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,AR=map(Path,[q[k]for k in('base','actor','archive_root')]);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir();sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
pool=publication=lease=dl=thread=None;stop=threading.Event();errors=[];started=time.monotonic()
def req(v,r):
 if not v:raise ValueError(r)
def load(p):return json.loads(Path(p).read_bytes())
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
 req(not errors and time.monotonic()-started<1800,'BASE12_Rs3_reader_wall_or_watchdog')
 req(shutil.disk_usage(B).free>=24*1024**3 and _allocated_output_bytes(O)<=4*1024**3,'BASE12_Rs3_reader_local_bound')
 req(shutil.disk_usage(AR).free>=8*1024**3,'BASE12_Rs3_reader_archive_floor')
 if lease:pool.heartbeat(lease['token'],ttl_seconds=1200)
 if dl:publication.heartbeat(dl['token'],ttl_seconds=1200)
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'BASE12_Rs3_reader_worker_changed');before=_source_snapshot(A,q['actor_commit'])
 req(shutil.disk_usage(B).free>=28*1024**3 and shutil.disk_usage(AR).free>=8*1024**3+2*1024**2,'BASE12_Rs3_reader_admission')
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');publication=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3')
 dependency=Path(q['shared_SDK_restoration']);resources=[dict(path=str(p),access=a)for p,a in[(C,'read'),(A,'read'),(O,'write'),(AR,'read'),(dependency,'read')]]
 lease=pool.reserve(q['job_id'],resources,ttl_seconds=1200,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=4*1024**3));dl=publication.reserve(q['job_id'],[dict(path=str(AR),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=2*1024**2))
 write('owner.json',dict(pid=__import__('os').getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def watch():
  while not stop.wait(15):
   try:guard()
   except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
 cat=load(resolve(q['source_catalogue'],AR));req(cat['original_source_files']==3048 and len(cat['cases'])==3,'BASE12_Rs3_reader_catalogue_scope')
 for name,key in [('bundle.json','bundle'),('primary.tar.xz','primary')]:shutil.copyfile(resolve(cat[key],AR),O/name)
 bundle=load(O/'bundle.json');restoration=restore_native_bundle(O/'bundle.json',O/'restored',compatibility=RETAIN_ALIASES);R=O/'restored';req(restoration['archive_members_verified']==cat['members'],'BASE12_Rs3_reader_missing_archive_member');write('restoration.json',restoration);inv=load(R/'original-inventory.json')
 for row in inv['source_records']:
  expected=bundle['members'][row['member']];req(expected['bytes']==row['record']['size']and expected['sha256']==row['record']['sha256'],'BASE12_Rs3_reader_original_inventory_join')
 cases=[]
 for c in cat['cases']:
  write('progress-'+c['case_id']+'.json',dict(phase='independent_original_full_Train_audit',case_id=c['case_id']));N=R/'cases'/c['case_id']/'native';job=load(N/'job.json');result=audit_execution('train',N,job);execution=load(N/'execution.json');req(result['training_outcome']==c['training_outcome']and result['completed_boundary']is False and execution['model_revision']==c['model_revision']and execution['native_execution_counts']==c['native_execution_counts'],'BASE12_Rs3_reader_original_Train_changed')
  write(c['case_id']+'-train-audit.json',result)
  rt=load(N.parent/'process/runtime.json');req(rt['runtime_fingerprint']==c['runtime_fingerprint']and rt['source_closure']==c['source_closure'],'BASE12_Rs3_reader_runtime_changed');loaded=load(N.parent/'process/loaded-files.json');req(len(loaded)==28,'BASE12_Rs3_reader_loaded_set')
  for item in loaded:
   pp=dependency/'actual-loaded-files'/item['sha256']/Path(item['path']).name;rec=file_record(pp);req(rec['size']==item['size']and rec['sha256']==item['sha256'],'BASE12_Rs3_reader_actual_loaded_dependency_bytes')
  cases.append(dict(case_id=c['case_id'],source_job=c['source_job'],source_files=c['source_files'],source_bytes=c['source_bytes'],training_outcome=c['training_outcome'],completed_boundary=False,model_revision=c['model_revision'],native_execution_counts=c['native_execution_counts'],full_original_Train_audited=True,actual_loaded_byte_files_verified=28,shared_runtime_fingerprint=c['runtime_fingerprint'],shared_source_closure=c['source_closure'],audit_record=file_record(O/(c['case_id']+'-train-audit.json'))))
  del result,execution,job;gc.collect();guard()
 req(sum(c['source_files']for c in cases)==3048 and _source_snapshot(A,q['actor_commit'])==before,'BASE12_Rs3_reader_source_or_case_scope')
 report=dict(kind='timelearner_BASE12_Rs3_original_Train_independent_reader',schema_version=1,source_catalogue=q['source_catalogue'],source_members_verified=cat['members'],original_source_files_verified=3048,original_source_bytes_verified=sum(c['source_bytes']for c in cases),cases=cases,all_original_Train_outcomes_preserved=True,all_84_loaded_byte_bindings_verified=True,shared_SDK_dependency_catalogue=cat['SDK_dependency_catalogue'],old_M40_kernel_receipts_retained=True,local_kernel_not_substituted_for_original=True,new_Native_calls=0,new_scientific_Train=False,whole_plan_complete=False)
 write('report.json',report);bp=O/'reader-control.bundle';subprocess.run(['git','-C',str(C),'bundle','create',str(bp),'HEAD'],check=True,capture_output=True);files={'control/request.json':C/'request.json','control/worker.py':C/'worker.py','control/source.bundle':bp}
 for pp in O.glob('*.json'):
  if pp.name!='bundle.json':files['reader/'+pp.name]=pp
 body=create_native_bundle(files,O/'receipt-primary',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store(O/'receipt-primary'/n,AR)for n in('bundle.json','primary.tar.xz')};catalogue=dict(report,bundle=objects['bundle.json'],primary=objects['primary.tar.xz'],members=len(body['members']),expanded_bytes=body['expanded_bytes'])
 write('catalogue.json',catalogue);ref=store(O/'catalogue.json',AR);named=AR/q['output_named_catalogue'];named.parent.mkdir(parents=True,exist_ok=True);write_json_record(named,catalogue,output_root=AR);req(file_record(named)['sha256']==ref['sha256'],'BASE12_Rs3_reader_named_output_changed');guard()
 write('terminal.json',dict(execution='completed',validity='independent_all3048_original_Train_files_and_3production_audits_and84_loaded_byte_bindings',catalogue=ref,named_catalogue=file_record(named),new_Native_calls=0,new_scientific_Train=False,whole_plan_complete=False))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 stop.set()
 if thread:thread.join(timeout=17)
 if dl:publication.release(dl['token'],note='Original BASE12 Rs3 reader receipt publication ended.')
 if lease:pool.release(lease['token'],note='Original BASE12 Rs3 independent restoration and full Train audit ended without Native replay.')
