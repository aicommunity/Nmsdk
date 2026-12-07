from pathlib import Path
import os,sys,json,time,traceback,threading,hashlib,subprocess,shutil
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,D=map(Path,[q[k]for k in ('base','actor','data')]);O=B/'readbacks'/q['job_id'];W=D/'workspaces/Windows20k-primary'/q['job_id'];I=D/'incoming/timelearner'/q['job_id']
assert not O.exists()and not W.exists()and not I.exists();O.mkdir();W.mkdir(parents=True);I.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
p=d=l=dl=thread=None;stop=threading.Event();errors=[];started=time.monotonic()
def req(v,r):
    if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
    req(not errors and time.monotonic()-started<1800 and not(C/'cancel.request').exists(),'Windows20k_primary_cancel_wall')
    req(shutil.disk_usage(B).free>=8*1024**3 and _allocated_output_bytes(O)<=8*1024**2,'Windows20k_primary_metadata_bound')
    req(shutil.disk_usage(D).free>=32*1024**3 and _allocated_output_bytes(W)+_allocated_output_bytes(I)<=2*1024**3,'Windows20k_primary_shared_bound')
    if l:p.heartbeat(l['token'],ttl_seconds=1200)
    if dl:d.heartbeat(dl['token'],ttl_seconds=1200)
try:
    req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'Windows20k_primary_worker_changed');_data_root(D);before=_source_snapshot(A,q['actor_commit'])
    p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(q['data_registry'])
    l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in ((A,'read'),(C,'read'),(O,'write'))],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=8*1024**2))
    dl=d.reserve(q['job_id'],[dict(path=str(v),access='write')for v in (W,I,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=2*1024**3))
    write('reservations.json',dict(main=l,data2=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    write('upload-admission.json',dict(incoming=str(I),expected_objects=q['expected_objects'],storage_id='53aa6baa-14da-4688-b16c-7bbd52b8dae3',reserved=True))
    def watch():
        while not stop.wait(10):
            try:guard()
            except BaseException as e:
                errors.append(repr(e));import _thread;_thread.interrupt_main();return
    thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
    while not(I/'upload-ready.json').is_file():guard();time.sleep(2)
    ready=json.loads((I/'upload-ready.json').read_bytes());req(ready['job_id']==q['job_id']and ready['expected_objects']==q['expected_objects'],'Windows20k_primary_upload_marker')
    req({x.name for x in I.iterdir()}=={'bundle.json','primary.tar.xz','upload-ready.json'},'Windows20k_primary_upload_namespace')
    for name,expected in q['expected_objects'].items():
        for attempt in range(2):
            path=I/name;digest=hashlib.sha256();size=0
            with path.open('rb')as f:
                for block in iter(lambda:f.read(1024**2),b''):digest.update(block);size+=len(block)
            req((size,digest.hexdigest())==(expected['size'],expected['sha256']),'Windows20k_primary_uploaded_bytes:'+name)
            if attempt==0:time.sleep(.02)
    restored=W/'restored';restoration=restore_native_bundle(I/'bundle.json',restored);guard()
    manifest=json.loads((I/'bundle.json').read_bytes());req(len(manifest['members'])==503 and manifest['expanded_bytes']==629171624,'Windows20k_primary_scope')
    original=restored/'source-job';controls=restored/'source-controls';source_q=json.loads((controls/'request.json').read_bytes());req(source_q['frequency_hz']==20000,'Windows20k_primary_frequency')
    for name,digest in source_q['assets'].items():req(hashlib.sha256((controls/name).read_bytes()).hexdigest()==digest,'Windows20k_primary_original_control_asset:'+name)
    result=json.loads((original/'train/process/result.json').read_bytes());req(result['execution']=='process_error'and result['all_processes_closed']and not(original/'train/native/execution.json').exists(),'Windows20k_primary_original_failure')
    csvs=list((original/'train/native').glob('train_stopped_trial_*.csv'));jsons=list((original/'train/native').glob('train_stopped_trial_*.json'));req(len(csvs)==len(jsons)==156,'Windows20k_primary_original_trial_count')
    gitdir=O/'Git-verifier';gitdir.mkdir();subprocess.run(['git','init','-q',str(gitdir)],check=True,capture_output=True)
    g=subprocess.run(['git','-C',str(gitdir),'bundle','verify',str(restored/'Git-controls/original-controls.bundle')],capture_output=True,timeout=45);req(g.returncode==0,'Windows20k_primary_original_Git_bundle')
    req(_source_snapshot(A,q['actor_commit'])==before,'Windows20k_primary_actor_changed');guard()
    objects={name:store_data2(I/name,D)for name in ('bundle.json','primary.tar.xz')}
    for ref in objects.values():resolve(ref,data_root=D)
    catalogue=dict(kind='timelearner_Windows8_20k_all_retained_source_primary',schema_version=1,source_job=q['source_job'],source_control_commit='62c848544d6568bd3ad6847663932e2d572d5a01',source_server='10.245.1.8',original_source_files=501,members=503,expanded_bytes=629171624,objects=objects,restoration=restoration,original_Train_process_result=result,retained_trial_CSVs=156,original_execution_file_available=False,final_model_or_certificate_available=False,classification_available=False,source_assets_all_verified=True,new_Windows_compute_or_audit_calls=0,new_Native_calls=0,new_Train=False,source_files_changed=False,scientific_verdict=None)
    write('catalogue.json',catalogue);ref=store_data2(O/'catalogue.json',D);resolve(ref,data_root=D);write('terminal.json',dict(execution='completed',validity='all_retained_interrupted_Windows_source_bytes_verified',catalogue=ref,members=503,retained_trial_CSVs=156,original_failure_preserved=True,new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
    write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
    stop.set()
    if thread:thread.join(timeout=12)
    if dl:d.release(dl['token'],note='Retained Windows source recovered and byte-archived on Linux; original failure unchanged.')
    if l:p.release(l['token'],note='No Windows/model/audit jobs or Train repeated.')
