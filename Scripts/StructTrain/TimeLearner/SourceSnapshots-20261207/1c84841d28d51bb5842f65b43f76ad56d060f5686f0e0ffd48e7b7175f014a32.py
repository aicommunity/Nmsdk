from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent
q=json.loads((C/'request.json').read_bytes())
B,A,AR,W=map(Path,[q[k]for k in('base','actor','archive_root','workspace')])
O=B/'readbacks'/q['job_id']
assert not O.exists()and not W.exists()
O.mkdir();W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1)
sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
main=archive=lease=al=None
started=time.monotonic()
def req(v,r):
    if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
    req(time.monotonic()-started<1200 and not(C/'cancel.request').exists(),'byte_supplement_cancel_or_wall')
    req(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(W)<=192*1024**2,'byte_supplement_local_floor_or_output')
    req(shutil.disk_usage(AR).free>=8*1024**3,'byte_supplement_archive_floor')
    if lease:main.heartbeat(lease['token'],ttl_seconds=1200)
    if al:archive.heartbeat(al['token'],ttl_seconds=1200)
try:
    req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'byte_supplement_worker_changed')
    req(file_record(AR/'archive.root.json')['sha256']==q['archive_marker_sha256'],'byte_supplement_archive_marker_changed')
    before=_source_snapshot(A,q['actor_commit'])
    main=Reservations.open_existing(B/'resource-reservations.sqlite3')
    archive=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3')
    req(shutil.disk_usage(AR).free>=8*1024**3+128*1024**2,'byte_supplement_archive_admission')
    roots=[Path(r['directory'])for r in q['phases']]
    prior_roots=[B/k/q['previous_refused_job']for k in('requests','readbacks')]
    read_roots=[A,C,AR,*roots,*prior_roots,*sorted({Path(r['path']).parent for r in q['loaded_records']})]
    lease=main.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access='read')for p in read_roots]+[dict(path=str(p),access='write')for p in(O,W)]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=256*1024**2))
    al=archive.reserve(q['job_id'],[dict(path=str(AR),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=128*1024**2))
    write('reservations.json',dict(main=lease,archive=al))
    write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    catpath=AR/q['source_catalogue_relative_path'];req(file_record(catpath)['sha256']==q['source_catalogue_sha256'],'byte_supplement_source_catalogue_changed')
    cat=json.loads(catpath.read_bytes());bp=resolve(cat['bundle'],AR);bundle=json.loads(bp.read_bytes())
    req(len(bundle['members'])==8909 and cat['members']==8909,'byte_supplement_original_inventory_changed')
    identities={ (v['bytes'],v['sha256'])for v in bundle['members'].values() }
    files={'source/catalogue.json':catpath,'source/bundle.json':bp}
    state=subprocess.check_output(['systemctl','--user','show','tl-'+q['previous_refused_job']+'.service','-p','MainPID'],text=True)
    req(state.strip()=='MainPID=0','byte_supplement_previous_attempt_live')
    for role,names in [('requests',['worker.py','request.json']),('readbacks',['worker.log'])]:
        for name in names:files['previous-refused-attempt/'+role+'/'+name]=B/role/q['previous_refused_job']/name
    closures=[];capture_links=[];original_records=[]
    for phase in q['phases']:
        root=Path(phase['directory']);name=phase['role']+'-'+phase['phase']
        for fname,key in [('process/loaded-files.json','loaded_file'),('native/execution.json','execution')]:
            path=root/fname;expected=phase[key]
            req(file_record(path)==expected,'byte_supplement_original_capture_changed:'+name+':'+fname)
            relative='source-0/'+phase['role']+'/'+phase['phase']+'/'+fname
            old=bundle['members'][relative]
            req(old==dict(bytes=expected['size'],sha256=expected['sha256']),'byte_supplement_original_archive_capture_mismatch')
            files['captures/'+name+'/'+Path(fname).name]=path
            capture_links.append(dict(phase=name,source_member=relative,original_record=expected))
        original_records.extend(json.loads((root/'process/loaded-files.json').read_bytes()))
        state=inspect(root/'process/contained');req(state['all_processes_closed'],'byte_supplement_original_group_live:'+name)
        closures.append(dict(phase=name,path=str(root/'process/contained'),state=state))
        guard()
    unique={r['path']:r for r in original_records}
    req(len(unique)==28 and len(original_records)==112 and unique=={r['path']:r for r in q['loaded_records']},'byte_supplement_capture_set_changed')
    already=[];added=[];records=[]
    for index,(path,expected)in enumerate(sorted(unique.items())):
        actual=file_record(Path(path));req(actual==expected,'byte_supplement_observed_library_changed:'+path)
        records.append(actual)
        if (actual['size'],actual['sha256'])in identities:
            matches=[n for n,v in bundle['members'].items()if v==dict(bytes=actual['size'],sha256=actual['sha256'])]
            already.append(dict(record=actual,original_members=matches))
        else:
            name='loaded-bytes/'+actual['sha256']+'/'+Path(path).name
            files[name]=Path(path);added.append(dict(record=actual,supplement_member=name))
        guard()
    producer=W/'producer.bundle'
    subprocess.run(['git','-C',str(C),'bundle','create',str(producer),'HEAD'],check=True,capture_output=True,timeout=30)
    files.update({'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json','producer/source-control.bundle':producer})
    proof=dict(kind='timelearner_original_loaded_bytes_archive_completion',schema_version=1,
        source_catalogue=file_record(catpath),source_bundle=cat['bundle'],source_primary=cat['primary'],
        source_archive_members=8909,capture_bindings=capture_links,original_groups_reobserved_closed=closures,
        phase_capture_bindings=112,unique_actual_loaded_records=28,already_in_original=already,added=added,
        all_original_capture_records_exact=True,all_current_library_bytes_equal_original_record=True,
        original_process_execution_not_recreated=True,original_training_outcome_unchanged=True,
        no_new_live_runtime_capture=True,new_Native_calls=0,new_Train=False,scientific_verdict=None)
    write('byte-coverage.json',proof);files['producer/byte-coverage.json']=O/'byte-coverage.json'
    body=create_native_bundle(files,W/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True)
    req((W/'primary/primary.tar.xz').stat().st_size<=96*1024**2,'byte_supplement_compressed_bound')
    objects={n:store(W/'primary'/n,AR)for n in('bundle.json','primary.tar.xz')}
    for ref in objects.values():resolve(ref,AR)
    for expected in records:req(file_record(Path(expected['path']))==expected,'byte_supplement_source_changed_after_archive')
    req(_source_snapshot(A,q['actor_commit'])==before,'byte_supplement_actor_changed')
    guard()
    catalogue=dict(kind='timelearner_Branch_Rs_COn_COff_loaded_byte_archive_supplement',schema_version=1,
        bundle=objects['bundle.json'],primary=objects['primary.tar.xz'],members=len(body['members']),expanded_bytes=body['expanded_bytes'],
        original_source_catalogue=file_record(catpath),original_source_bundle=cat['bundle'],original_source_primary=cat['primary'],
        original_capture_phase_bindings=112,unique_actual_loaded_records=28,
        already_present_in_original_archive=len(already),new_loaded_file_members=len(added),
        original_capture_byte_coverage_complete=True,original_training_outcome='budget_exhausted',
        original_process_execution_not_recreated=True,independent_restoration_complete=False,new_Native_calls=0,new_Train=False,
        scientific_verdict=None)
    write('catalogue.json',catalogue);ref=store(O/'catalogue.json',AR)
    named=AR/q['catalogue_relative_path'];named.parent.mkdir(parents=True,exist_ok=True)
    write_json_record(named,catalogue,output_root=AR)
    req(file_record(named)['sha256']==ref['sha256'],'byte_supplement_named_bytes_differ')
    guard();write('terminal.json',dict(execution='completed',validity='original_loaded_bytes_complete',catalogue=ref,
        named_catalogue=file_record(named),members=len(body['members']),unique_loaded_records=28,
        archived_loaded_files=len(added),already_in_source_archive=len(already),original_training_outcome_unchanged=True,
        independent_restoration_complete=False,new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
    write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True,new_Train=False))
    raise
finally:
    if al:archive.release(al['token'],note='Original captured-byte supplement publication ended; no Native call.')
    if lease:main.release(lease['token'],note='Read-only original Train/capture check ended; original files retained.')
