from pathlib import Path
import gc,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,AR=map(Path,[q[k]for k in('base','actor','archive_root')]);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir()
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
pool=disk=lease=dl=thread=None;stop=threading.Event();errors=[];started=time.monotonic()
def req(v,r):
    if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
    req(not errors and time.monotonic()-started<3600 and not(C/'cancel.request').exists(),'Cpair8227_cancel_or_wall')
    req(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=6*1024**3,'Cpair8227_local_floor_or_bound')
    req(shutil.disk_usage(AR).free>=8*1024**3,'Cpair8227_archive_floor')
    if lease:pool.heartbeat(lease['token'],ttl_seconds=1200)
    if dl:disk.heartbeat(dl['token'],ttl_seconds=1200)
try:
    req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'Cpair8227_worker_changed');before=_source_snapshot(A,q['actor_commit'])
    req(shutil.disk_usage(B).free>=38*1024**3,'Cpair8227_initial_disk_admission')
    pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3')
    lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(O,'write'),(AR,'read')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=6*1024**3))
    dl=disk.reserve(q['job_id'],[dict(path=str(AR),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=16*1024**2))
    write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    def watch():
        while not stop.wait(10):
            try:guard()
            except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
    thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
    path=AR/q['catalogue_relative_path'];req(file_record(path)['sha256']==q['catalogue_sha256'],'Cpair8227_catalogue_changed')
    cat=json.loads(path.read_bytes());req(cat['members']==8227,'Cpair8227_source_scope')
    packet=O/'packet';packet.mkdir();shutil.copyfile(resolve(cat['bundle'],AR),packet/'bundle.json');shutil.copyfile(resolve(cat['primary'],AR),packet/'primary.tar.xz')
    bundle=json.loads((packet/'bundle.json').read_bytes());identities={(v['bytes'],v['sha256'])for v in bundle['members'].values()}
    write('progress.json',dict(phase='restore_all8227_original_members'))
    restored=O/'restored';restoration=restore_native_bundle(packet/'bundle.json',restored,compatibility=RETAIN_ALIASES)
    req(restoration['archive_members_verified']==8227,'Cpair8227_missing_original_member');write('restoration.json',restoration);guard()
    cases=[]
    for pid,expected in [('asymrm_c1nf','invalid_observation'),('tau_h0_cquarter','budget_exhausted')]:
        write('progress-'+pid+'.json',dict(phase='full_production_Train_audit',profile_id=pid))
        N=restored/'source-0'/pid/'train/native';job=json.loads((N/'job.json').read_bytes());audit=audit_execution('train',N,job)
        req(audit['training_outcome']==expected and not audit['completed_boundary'],'Cpair8227_source_outcome_changed:'+pid)
        write(pid+'-Train-audit.json',audit);ex=json.loads((N/'execution.json').read_bytes());source=next(x for x in cat['cases']if x['profile_id']==pid)
        req(ex['model_revision']==source['model_revision']and ex['native_execution_counts']==source['native_execution_counts'],'Cpair8227_source_state_changed:'+pid)
        loaded=restored/'source-0'/pid/'train/process/loaded-files.json';records=json.loads(loaded.read_bytes())
        missing=[r for r in records if(r['size'],r['sha256'])not in identities];req(not missing,'Cpair8227_archived_loaded_bytes_missing:'+pid)
        cases.append(dict(profile_id=pid,training_outcome=expected,completed_boundary=False,model_revision=ex['model_revision'],native_execution_counts=ex['native_execution_counts'],loaded_record_count=len(records),all_loaded_records_have_restored_byte_matches=True,original_process_ownership_not_reattested=True))
        del job,audit,ex,source,records;gc.collect();guard()
    req(_source_snapshot(A,q['actor_commit'])==before,'Cpair8227_actor_changed')
    report=dict(kind='timelearner_Classic_Rs_AsymRm_Cpair_full8227_independent_acceptance',schema_version=1,source_catalogue=file_record(path),source_bundle=cat['bundle'],source_primary=cat['primary'],restoration=restoration,cases=cases,all_source_train_packages_audited=True,all_captured_loaded_records_have_archived_bytes=True,source_training_outcomes_unchanged=True,original_process_ownership_not_reattested=True,new_Native_calls=0,new_Train=False,scientific_verdict=None)
    write('report.json',report)
    files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
    for p in O.glob('*.json'):files['reader/'+p.name]=p
    body=create_native_bundle(files,O/'reader-primary',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store(O/'reader-primary'/n,AR)for n in('bundle.json','primary.tar.xz')}
    catalogue=dict(report,bundle=objects['bundle.json'],primary=objects['primary.tar.xz'],members=len(body['members']),expanded_bytes=body['expanded_bytes'])
    write('catalogue.json',catalogue);ref=store(O/'catalogue.json',AR);named=AR/q['output_catalogue_relative_path'];named.parent.mkdir(parents=True,exist_ok=True);write_json_record(named,catalogue,output_root=AR);req(file_record(named)['sha256']==ref['sha256'],'Cpair8227_named_catalogue_changed')
    write('terminal.json',dict(execution='completed',validity='independent_all8227_members_and_both_original_Train_audits',catalogue=ref,named_catalogue=file_record(named),verified_original_members=8227,source_cases=cases,original_process_ownership_not_reattested=True,new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
    write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
    stop.set()
    if thread:thread.join(timeout=12)
    if dl:disk.release(dl['token'],note='Full8227 independent Train reader receipt publication ended.')
    if lease:pool.release(lease['token'],note='Full8227 archive restoration and original Train audit ended; no Native call.')
