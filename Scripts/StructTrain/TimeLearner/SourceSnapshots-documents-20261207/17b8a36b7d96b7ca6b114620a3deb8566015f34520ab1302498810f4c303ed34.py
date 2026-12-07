"""Archive closed matched physical observations and exact runtimes; never repeat Train."""
from pathlib import Path, PurePosixPath
import os,sys,json,time,traceback,subprocess,threading,shutil

def regression_assessments(request, roots):
    """Bind closed regression gates without treating failed assertions as PASS."""
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    rows=request['regression_assessments']
    if not isinstance(rows,list) or not 2<=len(rows)<=8:
        raise ValueError('regression_primary_assessments_required')
    if len({r['label'] for r in rows})!=len(rows) or len({r['record']['path'] for r in rows})!=len(rows):
        raise ValueError('regression_primary_duplicate_assessment')
    result=[]
    for row in rows:
        path=Path(row['record']['path'])
        if not any(path.is_relative_to(root) for root in roots.values()) or file_record(path)!=row['record']:
            raise ValueError('regression_primary_gate_changed')
        gate=json.loads(path.read_bytes())
        expected=row['expected']
        if set(expected)!={'execution','validity','assertion_status'} or any(gate[k]!=v for k,v in expected.items()):
            raise ValueError('regression_primary_gate_outcome_mismatch')
        if gate['inventory']['expected']!=gate['inventory']['observed'] or gate['inventory']['observed']!=2:
            raise ValueError('regression_primary_gate_inventory_mismatch')
        result.append(dict(label=row['label'],record=row['record'],actual=expected))
    return dict(kind='closed_native_regression_assessments',records=result,
                acceptance_scope=request['acceptance_scope'],new_Train=False,scientific_verdict=None)


def add_declared_runtimes(files, request):
    """Retain exact manifest-declared executable, INI, compiler and libraries."""
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    records=request.get('runtime_manifests',{})
    for label,record in records.items():
        if not label.isalnum():
            raise ValueError('primary_runtime_label')
        path=Path(record['path'])
        if file_record(path)!=record:
            raise ValueError('primary_runtime_manifest_changed')
        runtime=json.loads(path.read_bytes());verify_runtime(runtime)
        files['runtimes/'+label+'/manifest.json']=path
        for row in [runtime['executable'],runtime['app_ini'],runtime['compiler'],*runtime['resolved_libraries']]:
            actual=file_record(Path(row['path']))
            if (actual['size'],actual['sha256'])!=(row['size'],row['sha256']):
                raise ValueError('primary_runtime_file_changed')
            files['runtimes/'+label+'/sha256/'+actual['sha256']]=Path(row['path']).resolve(strict=True)
    return bool(records)


def declared_runtime_resources(request):
    parents=set()
    for record in request.get('runtime_manifests',{}).values():
        path=Path(record['path']);runtime=json.loads(path.read_bytes());parents.add(path.parent)
        for row in [runtime['executable'],runtime['app_ini'],runtime['compiler'],*runtime['resolved_libraries']]:
            parents.add(Path(row['path']).resolve(strict=True).parent)
    return [dict(path=str(p),access='read') for p in sorted(parents)]


def run(request):
    sys.dont_write_bytecode=True;C=Path(request).resolve(strict=True).parent;q=json.loads((C/'request.json').read_bytes());B,A,D,AR=map(Path,[q[k]for k in('base','actor','data','archive')]);O=B/'readbacks'/q['job_id'];W=D/'workspaces/matched-comparison-primary'/q['job_id'];assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True);log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record,_write_new_encoded_json_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
    from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve,store
    from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIASES
    from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
    from Scripts.StructTrain.TimeLearner.closed_native_collection import verify_closed_namespace
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    main=disk=lease=dl=thread=None;archive_disk=archive_lease=None;stop=threading.Event();errors=[];begun=time.monotonic()
    def req(v,r):
     if not v:raise ValueError(r)
    def load(p):return json.loads(Path(p).read_bytes())
    def write(n,v):return write_json_record(O/n,v,output_root=O)
    def guard():
     req(not errors and time.monotonic()-begun<7200 and not(C/'cancel.request').exists(),'cold_primary_cancel_wall_or_monitor');req(shutil.disk_usage(B).free>=q.get('minimum_metadata_free_bytes',8*1024**3) and _allocated_output_bytes(O)<=32*1024**2,'cold_primary_metadata_bound');req(shutil.disk_usage(D).free>=32*1024**3 and _allocated_output_bytes(W)<=2*1024**3,'cold_primary_shared_bound')
     if lease:main.heartbeat(lease['token'],ttl_seconds=1200)
     if dl:disk.heartbeat(dl['token'],ttl_seconds=1200)
     if archive_lease:archive_disk.heartbeat(archive_lease['token'],ttl_seconds=1200)
    try:
     catalogue_name=q.get('named_catalogue','experiments/2026-12-04/M40-matched-ClassicNs-legacy-complete-primary-20261204.json')
     req(type(catalogue_name)is str and catalogue_name.startswith('experiments/') and catalogue_name.endswith('.json') and str(PurePosixPath(catalogue_name))==catalogue_name and '..'not in PurePosixPath(catalogue_name).parts and '\\'not in catalogue_name,'matched_primary_catalogue_name')
     req(AR.stat().st_dev==B.stat().st_dev or q.get('archive_registry'),'matched_primary_separate_archive_volume_requires_reservation');req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'cold_primary_worker_changed');_data_root(D);before=_source_snapshot(A,q['actor_commit']);roots={k:Path(v)for k,v in q['roots'].items()}
     collection=q.get('collection_kind','matched_physical_evaluation');req(collection in ('matched_physical_evaluation','closed_native_regression'),'primary_collection_kind')
     history_contract=q.get('training_history_contract','historical_classic_export_failure');req(history_contract in ('historical_classic_export_failure','bytes_only'),'primary_training_history_contract')
     if collection=='closed_native_regression':
      gate=regression_assessments(q,roots)
     else:
      gate=load(roots['evaluation-metadata']/'terminal.json');req(gate['execution']=='completed' and gate['validity']=='complete_actual_frozen_evaluation','matched_primary_evaluation_not_complete')
     for name in q['source_jobs']:
      state=subprocess.check_output(['systemctl','--user','show','tl-'+name,'-p','MainPID','-p','ActiveState'],text=True);req('MainPID=0\n'in state,'cold_primary_controller_live')
     closures=[dict(path=p,state=inspect(Path(p))) for p in q['contained_groups']];req(all(r['state']['all_processes_closed']for r in closures),'matched_primary_Native_live');write('source-closure.json',dict(groups=closures,all_processes_closed=True))
     main=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(Path(q['data_registry']));lease=main.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(AR,'read'if q.get('archive_registry')else'write'),(B/'requests','read'),(O,'write')]+[(v,'read')for v in roots.values()]]+declared_runtime_resources(q)),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=(32 if q.get('archive_registry')else 40)*1024**2));dl=disk.reserve(q['job_id'],[dict(path=str(p),access='write')for p in(W,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=4*1024**3));
     if q.get('archive_registry'):
      archive_disk=Reservations.open_existing(q['archive_registry']);archive_lease=archive_disk.reserve(q['job_id'],[dict(path=str(AR),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=8*1024**2))
     write('reservations.json',dict(main=lease,shared=dl,archive=archive_lease));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
     def watch():
      while not stop.wait(10):
       try:guard()
       except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
     thread=threading.Thread(target=watch,daemon=True);thread.start();guard();files={};checks=[]
     for label,R in roots.items():
      row=snapshot(R.parent,[R.name]);regular={n:dict(bytes=v['bytes'],sha256=v['sha256'])for n,v in row['regular'][R.name].items()};links=row['links'][R.name];declarations=[dict(root=str(R),relative_path=n,expected_bytes=v['bytes'],expected_sha256=v['sha256'])for n,v in regular.items()];verify_closed_namespace(R,declarations,links);checks.append((R,declarations,links))
      for n in regular:files[label+'/'+n]=R/n
      for n in links:
       p=R/n;target=p.resolve(strict=True);req(p.name in ALIASES and target.is_relative_to(R)and target.is_file(),'cold_primary_unsupported_alias');files[label+'/'+n]=target
      guard()
     for name in q['source_jobs']:
      source=B/'requests'/name;head=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip();dest=W/(name+'-controls.bundle');subprocess.run(['git','-C',str(source),'bundle','create',str(dest),'HEAD'],check=True,capture_output=True,timeout=120);subprocess.run(['git','-C',str(source),'bundle','verify',str(dest)],check=True,capture_output=True);files['control-Git/'+dest.name]=dest
      for folder,dirs,names in os.walk(source):
       dirs[:]=[n for n in dirs if n!='.git']
       for n in names:
        p=Path(folder)/n
        if n!='.git':req(not p.is_symlink(),'cold_primary_control_alias');files['controls/'+name+'/'+p.relative_to(source).as_posix()]=p
      req(subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()==head,'cold_primary_control_Git_changed')
     declared_runtime_bytes=add_declared_runtimes(files,q)
     source_limit=q.get('maximum_source_bytes',1024**3);req(type(source_limit)is int and 0<source_limit<=2*1024**3,'cold_primary_source_budget_invalid')
     files['producer/worker.py']=C/'worker.py';files['producer/request.json']=C/'request.json';files['producer/source-closure.json']=O/'source-closure.json';req(sum(p.stat().st_size for p in files.values())<=source_limit,'cold_primary_source_bound');bundle=create_native_bundle(files,W/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store_data2(W/'primary'/n,D)for n in('bundle.json','primary.tar.xz')}
     for ref in objects.values():resolve(ref,AR,data_root=D)
     for R,declarations,links in checks:verify_closed_namespace(R,declarations,links);guard()
     if collection=='closed_native_regression':
      req(regression_assessments(q,roots)==gate,'regression_primary_assessment_changed_after_pack')
     if declared_runtime_bytes:add_declared_runtimes({},q)
     req(_source_snapshot(A,q['actor_commit'])==before,'cold_primary_actor_changed')
     if collection=='closed_native_regression':
      req(declared_runtime_bytes,'regression_primary_declared_runtimes_required')
      cat=dict(kind='timelearner_closed_native_regression_primary',schema_version=1,objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],regression=gate,manifest_declared_runtime_bytes_included=True,full_process_loaded_library_closure_attested=False,new_Train=False,source_files_deleted=False,independent_restoration_complete=False,scientific_verdict=None)
     else:
      cat=dict(kind='timelearner_matched_full_physical_model_primary',schema_version=1,objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],evaluation=gate,source_training_scope=q['source_training_scope'],runtime_archives_included=True,full_native_Classic_history_available=False,original_export_failure_retained=True,new_Train=False,source_files_deleted=False,independent_restoration_complete=False,scientific_verdict=None)
      if history_contract=='bytes_only':
       del cat['full_native_Classic_history_available'];del cat['original_export_failure_retained'];cat['training_history_audited']=False
     write('catalogue.json',cat);req((O/'catalogue.json').stat().st_size<=1024**2,'matched_primary_catalogue_byte_bound');ref=store(O/'catalogue.json',AR);named=AR/catalogue_name;named.parent.mkdir(parents=True,exist_ok=True);_write_new_encoded_json_record(named,(O/'catalogue.json').read_bytes(),output_root=AR);req(file_record(named)['sha256']==ref['sha256'],'cold_primary_named_catalogue_changed');guard();write('terminal.json',dict(execution='completed',validity=('valid_complete_closed_native_regression_primary' if collection=='closed_native_regression' else 'valid_complete_matched_physical_primary'),catalogue=ref,named_catalogue=file_record(named),objects=objects,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],compressed_bytes=(W/'primary/primary.tar.xz').stat().st_size,independent_restoration_complete=False,new_Train=False,scientific_verdict=None))
    except BaseException as e:
     write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True,new_Train=False));raise
    finally:
     stop.set()
     if thread:thread.join(timeout=15)
     if archive_lease:archive_disk.release(archive_lease['token'],note='Matched primary catalogue publication ended')
     if dl:disk.release(dl['token'],note='Cold physical gate complete primary ended; source retained')
     if lease:main.release(lease['token'],note='Cold physical gate archive ended; no new Native')

if __name__ == "__main__":
    run(sys.argv[1])
