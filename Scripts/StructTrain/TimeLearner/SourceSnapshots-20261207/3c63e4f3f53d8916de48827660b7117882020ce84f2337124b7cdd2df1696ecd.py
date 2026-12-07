from pathlib import Path
import gc,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,AR,W=map(Path,[q[k]for k in('base','actor','archive_root','workspace')]);O=B/'readbacks'/q['job_id']
assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
from Scripts.StructTrain.TimeLearner.closed_native_collection import verify_closed_namespace
pool=disk=lease=dl=thread=None;stop=threading.Event();errors=[];started=time.monotonic()
def req(v,r):
    if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
    req(not errors and time.monotonic()-started<1800 and not(C/'cancel.request').exists(),'Asym24_cancel_or_wall')
    req(shutil.disk_usage(B).free>=8*1024**3 and _allocated_output_bytes(O)<=128*1024**2,'Asym24_Data_floor_or_output')
    req(shutil.disk_usage(W).free>=24*1024**3 and _allocated_output_bytes(W)<=256*1024**2,'Asym24_local_floor_or_output')
    if lease:pool.heartbeat(lease['token'],ttl_seconds=1200)
    if dl:disk.heartbeat(dl['token'],ttl_seconds=1200)
try:
    req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'Asym24_worker_changed');before=_source_snapshot(A,q['actor_commit'])
    roots={x['label']:Path(x['path'])for x in q['roots']}
    closures=[dict(path=x,state=inspect(Path(x)))for x in q['contained_groups']]
    req(len(closures)==5 and all(x['state']['all_processes_closed']for x in closures),'Asym24_original_Native_not_closed')
    req(shutil.disk_usage(B).free>=8*1024**3+256*1024**2,'Asym24_Data_admission')
    pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-cadence-os.sqlite3')
    paths=[(C,'read'),(A,'read'),(O,'write'),(AR,'write')]+[(r,'read')for r in roots.values()]+[(Path(x['path']),'read')for x in q['controls']]
    lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in paths]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=256*1024**2))
    dl=disk.reserve(q['job_id'],[dict(path=str(W),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=256*1024**2))
    write('reservations.json',dict(main=lease,local_workspace=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    def watch():
        while not stop.wait(10):
            try:guard()
            except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
    thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
    sourcecat=AR/q['Train_dependency']['relative_path'];req(file_record(sourcecat)['sha256']==q['Train_dependency']['sha256'],'Asym24_Train_dependency_changed')
    cases=[]
    for phase in('baseline','confirmation','frozen-test'):
        N=roots['recognition']/phase/'native';job=json.loads((N/'job.json').read_bytes());model=job['source_model_data']
        audit=audit_execution('physical-model-evaluate',N,job,(model,));physical=audit_physical_model_data(model,frozen=True)
        metrics=audit['metrics'];spec,observations=load_physical_model_data_evaluation(N/'evaluation.json');timing=summarize_trial_timing(spec,observations,metrics)
        req(audit['frozen_model_verified']and metrics['validity']=='valid'and len(metrics['trials'])==8,'Asym24_incomplete_or_mutable_observations:'+phase)
        if phase in('confirmation','frozen-test'):
            req({k:metrics['pooled_counts'][k]for k in('TP','FP','FN','TN')}==q['expected_Test_counts']and physical['model_revision']==q['recognition_revision']and physical['effective_threshold']==q['threshold'],'Asym24_selected_Test_or_threshold_changed')
        write(phase+'-audit.json',audit);write(phase+'-timing.json',timing)
        cases.append(dict(profile_id='asymrm_c1nf',phase=phase,primary_member_prefix='recognition/'+phase+'/native',model_revision=physical['model_revision'],threshold=physical['effective_threshold'],counts=metrics['pooled_counts'],timing=timing))
        del job,model,audit,physical,metrics,spec,observations;gc.collect();guard()
    files={'dependency/original-Train-catalogue.json':sourcecat};checks=[]
    for label,root in roots.items():
        snap=snapshot(root.parent,[root.name]);regular={n:dict(bytes=v['bytes'],sha256=v['sha256'])for n,v in snap['regular'][root.name].items()};links=snap['links'][root.name]
        declarations=[dict(root=str(root),relative_path=n,expected_bytes=v['bytes'],expected_sha256=v['sha256'])for n,v in regular.items()]
        verify_closed_namespace(root,declarations,links);checks.append((root,declarations,links))
        for n in regular:files[label+'/'+n]=root/n
        for n in links:
            target=(root/n).resolve(strict=True);req((root/n).name in ALIASES and target.is_relative_to(root)and target.is_file(),'Asym24_unsupported_alias');files[label+'/'+n]=target
        guard()
    control_commits={}
    for source in q['controls']:
        root=Path(source['path']);head=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip();req(head==source['commit'],'Asym24_original_control_changed')
        dest=W/(source['job']+'.bundle');subprocess.run(['git','-C',str(root),'bundle','create',str(dest),'HEAD'],check=True,capture_output=True,timeout=60);files['Git-controls/'+source['job']+'.bundle']=dest;control_commits[source['job']]=head
        for folder,dirs,names in os.walk(root):
            dirs[:]=[d for d in dirs if d!='.git']
            for name in names:
                path=Path(folder)/name;req(not path.is_symlink(),'Asym24_control_alias');files['controls/'+source['job']+'/'+path.relative_to(root).as_posix()]=path
    write('source-closure.json',dict(original_groups=closures,outer_controller_cgroup_attested=False,original_Train_outcome='invalid_observation',training_certificate_transferred=False,source_runtime_not_updated=True,new_Train=False))
    for name in('request.json','worker.py'):files['producer/'+name]=C/name
    files['producer/source-closure.json']=O/'source-closure.json'
    for phase in('baseline','confirmation','frozen-test'):
        for suffix in('-audit.json','-timing.json'):files['producer/'+phase+suffix]=O/(phase+suffix)
    req(sum(p.stat().st_size for p in files.values())<=512*1024**2,'Asym24_source_bound')
    body=create_native_bundle(files,W/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True)
    req((W/'primary/primary.tar.xz').stat().st_size<=128*1024**2,'Asym24_compressed_bound')
    objects={n:store(W/'primary'/n,AR)for n in('bundle.json','primary.tar.xz')}
    for ref in objects.values():resolve(ref,AR)
    for root,declarations,links in checks:verify_closed_namespace(root,declarations,links)
    req(_source_snapshot(A,q['actor_commit'])==before,'Asym24_actor_changed');guard()
    cat=dict(kind='timelearner_Classic_Rs_AsymRm_existing_diagnostic24_primary',schema_version=1,bundle=objects['bundle.json'],primary=objects['primary.tar.xz'],members=len(body['members']),expanded_bytes=body['expanded_bytes'],cases=cases,original_Train_dependency=file_record(sourcecat),source_control_commits=control_commits,source_groups_reobserved_closed=True,original_Train_outcome='invalid_observation',training_certificate_transferred=False,independent_restoration_complete=False,figures_not_created_by_this_collection=True,new_Native_calls=0,new_Train=False,scientific_verdict=None)
    write('catalogue.json',cat);ref=store(O/'catalogue.json',AR);named=AR/q['catalogue_relative_path'];named.parent.mkdir(parents=True,exist_ok=True);write_json_record(named,cat,output_root=AR);req(file_record(named)['sha256']==ref['sha256'],'Asym24_named_bytes_changed')
    write('terminal.json',dict(execution='completed',validity='existing_diagnostic24_primary_archived',catalogue=ref,named_catalogue=file_record(named),members=len(body['members']),expanded_bytes=body['expanded_bytes'],compressed_bytes=(W/'primary/primary.tar.xz').stat().st_size,cases=cases,source_groups_closed=5,new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
    write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True,new_Train=False));raise
finally:
    stop.set()
    if thread:thread.join(timeout=12)
    if dl:disk.release(dl['token'],note='Existing Asym recognition archive workspace ended.')
    if lease:pool.release(lease['token'],note='Closed existing24-observation primary publication; no Native call.')
