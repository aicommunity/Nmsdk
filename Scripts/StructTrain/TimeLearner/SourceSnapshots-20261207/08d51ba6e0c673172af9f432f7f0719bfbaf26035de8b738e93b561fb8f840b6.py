from pathlib import Path
import datetime,gc,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,S,SC,arc=map(Path,[q['base'],q['actor'],q['source'],q['source_controls'],q['archive']]);O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,audit_run_manifest
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
def load(p):return json.loads(p.read_bytes())
def require(v,why):
    if not v:raise RuntimeError(why)
def write(p,v):
    return write_json_record(p,v,output_root=arc if p.is_relative_to(arc)else O)['file']
require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and not O.exists(),'new_closed_pair_audit_required')
require(arc.resolve(strict=True)==arc,'canonical_archive_directory_alias')
require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'canonical_marker_changed')
before=_source_snapshot(A,q['actor_commit']);begun=time.monotonic();pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
while not (S/'terminal.json').is_file():
    require(not (S/'failure.json').exists(),'closed_pair_source_failed_preserved')
    require(time.monotonic()-begun<q['wait_seconds'] and not(C/'cancel.request').exists(),'source_wait_budget');time.sleep(10)
require(load(S/'terminal.json')['execution']=='completed' and load(S/'terminal.json')['new_cold_Train_attempts']==2,'both_source_cases_required')
while pool.inspect()['reserved']['slots']:
    require(time.monotonic()-begun<q['wait_seconds']+120,'original_pair_lease_not_released');time.sleep(2)
owner=load(S/'owner.json');stat=Path('/proc',str(owner['pid']),'stat');require(not stat.exists() or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks']),'pair_owner_still_live')
groups=list(S.glob('**/process/contained/request.json'));expected_groups={pid+'/'+phase+'/process/contained/request.json'for pid in ['asymrm_c1nf','tau_h0_cquarter']for phase in ['preflight','train']+['reference-readiness-'+str(i)+'/run'for i in range(4)]};require({p.relative_to(S).as_posix()for p in groups}==expected_groups and all(inspect(p.parent)['all_processes_closed']for p in groups),'twelve_original_groups_must_be_closed')
runtime=Path(q['runtime']);rt=load(runtime);rr=file_record(runtime);sdk=Path(q['sdk']);require(rr['sha256']==q['runtime_sha256'] and source_closure(sdk)==rt['source_closure'],'unchanged_compiled_runtime_required')
require(shutil.disk_usage(B).free>=q['minimum_free_bytes']+3*1024**3,'pair_audit_disk_admission')
lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(S,'read'),(SC,'read'),(sdk,'read'),(Path(rt['executable']['path']).parent,'read'),(arc,'read'),(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=10*1024**3,disk_bytes=3*1024**3))
O.mkdir();archive_lease=None;write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));stop=threading.Event();errors=[];started=time.monotonic();lock=threading.Lock()
def guard():
    require(not errors and time.monotonic()-started<18000 and not(C/'cancel.request').exists(),'pair_audit_wall_or_cancel')
    require(shutil.disk_usage(B).free>=q['minimum_free_bytes'] and _allocated_output_bytes(O)<=2*1024**3,'pair_audit_disk_floor_or_output_budget')
    with lock:
        pool.heartbeat(lease['token'],ttl_seconds=900)
        if archive_lease is not None:archive_pool.heartbeat(archive_lease['token'],ttl_seconds=900)
    require(shutil.disk_usage(arc).free>=8*1024**3,'archive_Data_disk_floor')
def watch():
    while not stop.wait(10):
        try:guard()
        except BaseException as e:errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
t=threading.Thread(target=watch,daemon=True);t.start()
try:
    ledger=B/'resource-reservations-archive-publication.sqlite3';archive_pool=Reservations.open_existing(ledger)if ledger.exists()else Reservations(ledger,capacity=dict(disk_bytes=512*1024**2),disk_root=arc);archive_lease=archive_pool.reserve(q['job_id']+'-publication',[dict(path=str(arc),access='write')],ttl_seconds=900,demands=dict(disk_bytes=512*1024**2))
    readiness=[]
    for rp in sorted(S.glob('*/reference-readiness-*/run/run-manifest.json')):
        proof=audit_run_manifest(rp);analysis=load(rp)['analysis'];require(proof['run_evidence_consistent']and analysis['observation_complete']and analysis['observation_valid'],'readiness_probe_full_audit_failed');readiness.append(dict(path=str(rp),manifest=file_record(rp),proof=proof));guard()
    require(len(readiness)==8,'all_eight_readiness_probes_required');write(O/'readiness-full-audit.json',dict(probes=readiness))
    cases=[]
    for pid in ['asymrm_c1nf','tau_h0_cquarter']:
        (O/'progress.json').write_text(json.dumps(dict(profile_id=pid,phase='full-closed-Train-data-audit',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+'\n')
        N=S/pid/'train/native';job=load(SC/(pid+'-job.json'));require(load(N/'job.json')==job,'source_training_job_changed')
        ex=load(N/'execution.json');audit=audit_execution('train',N,job);require(audit['training_outcome']==ex['training_outcome'] and audit['completed_boundary']==ex['completed_boundary'],'original_training_outcome_changed');write(O/(pid+'-Train-audit.json'),audit)
        package=N/ex['package_path'];rec=file_record(package);projection=project_file(package,O/(pid+'-actual-solo-DATA.json'),expected_bytes=rec['size'],expected_sha256=rec['sha256'],maximum_source_bytes=1024**3,maximum_output_bytes=128*1024**2);write(O/(pid+'-projection.json'),projection);model=load(Path(projection['output']['path']));summary=load(N/'train_stopped_summary.json') if not ex['completed_boundary']else None
        cases.append(dict(profile_id=pid,training_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'],native_execution_counts=ex['native_execution_counts'],model_revision=ex['model_revision'],actual_parameters=model['parameters'],physical_DATA=projection,terminal_selection_event_present=bool(summary and summary.get('terminal_event')),training_certificate_transferred=False,classification_not_performed=True))
        del audit,job,model,summary;gc.collect();guard()
    def git(*args):return subprocess.check_output(['git','-C',str(SC),*args],stderr=subprocess.STDOUT)
    head=git('rev-parse','HEAD').decode().strip();require(head==q['source_control_commit'],'original_controls_changed')
    for name in git('ls-tree','-r','--name-only',head).decode().splitlines():require((SC/name).read_bytes()==git('show',head+':'+name),'original_control_bytes_changed')
    git('bundle','create',str(O/'source-controls.bundle'),'HEAD');write(O/'report.json',dict(cases=cases,original_source_control_commit=head,original_source_closure=rt['source_closure'],source_actor_commit=q['actor_commit'],original_training_statuses_retained=True,new_native_model_calls=0,source_kernel_groups_reobserved_closed=True,scientific_verdict=None))
    files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py','audit/source-controls.bundle':O/'source-controls.bundle'}
    for i,root in enumerate([S,SC,A,sdk]):
        for folder,dirs,names in os.walk(root,followlinks=False):
            dirs[:]=sorted(d for d in dirs if d!='.git');require(not any((Path(folder)/d).is_symlink()for d in dirs),'source_directory_alias')
            for name in sorted(names):
                if name=='.git':continue
                p=Path(folder)/name
                if p.is_symlink():require(p.parent.name=='EventsLog' and p.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL'] and p.resolve(strict=True).parent==p.parent,'unexpected_source_alias')
                files['source-'+str(i)+'/'+p.relative_to(root).as_posix()]=p
    for p in S.glob('**/process/loaded-files.json'):
        for r in load(p):
            source=Path(r['path']);actual=file_record(source);require(actual['size']==r['size'] and actual['sha256']==r['sha256'],'actual_loaded_bytes_changed');files['actual-loaded-files/'+r['sha256']+'/'+source.name]=source
    for p in O.glob('*.json'):files['audit/'+p.name]=p
    require(sum(p.stat().st_size for p in files.values())<=16*1024**3,'source_expanded_byte_budget')
    body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);guard();require(body['archive_bytes']+file_record(O/'bundle/bundle.json')['size']<=512*1024**2,'canonical_publication_budget')
    require(_source_snapshot(A,q['actor_commit'])==before and source_closure(sdk)==rt['source_closure'] and file_record(runtime)==rr,'source_after_check')
    receipt=dict(kind='timelearner_Worker4_Classic_Ns_AsymRm_Cpair_full_primary',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],cases=cases,original_source_closure=rt['source_closure'],materialized_SDK_sources_included=True,source_control_commit=head,full_native_Train_audit_passed=True,independent_restore_pending=True,source_groups_reobserved_closed=True,source_data_retained=True,new_native_model_calls=0,classification_not_performed=True,scientific_verdict=None)
    catalogue=arc/'experiments/2026-12-01'/(q['job_id']+'.json');catalogue_record=write(catalogue,receipt);write(O/'terminal.json',dict(execution='completed',catalogue=catalogue_record,receipt=receipt,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
    write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,source_data_retained=True,no_native_retry=True));raise
finally:
    stop.set();t.join(15)
    if archive_lease is not None:archive_pool.release(archive_lease['token'],note='Metadata-only writer stopped; no Native children were launched; partial artifacts and failures are retained.')
    pool.release(lease['token'],note='Full closed physical-pair audit and external primary publication ended; no native model calls.')
