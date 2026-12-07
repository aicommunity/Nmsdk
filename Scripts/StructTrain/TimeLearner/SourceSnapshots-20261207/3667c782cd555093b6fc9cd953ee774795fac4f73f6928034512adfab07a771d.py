"""One audited DATA -> identity recognition -> SameMatrix -> frozen Test.

Only workflow composition: all native work, primary audits, model edits and
portable collection use existing production APIs. No Train is reachable.
The shared reviewed parent owns the continuous context, report IO and NAS lock.
"""
from pathlib import Path
import gc,hashlib,json,os,shutil,sys,tarfile,threading,time,traceback
sys.dont_write_bytecode=True
G=1024**3;M=1024**2
qpath=Path(sys.argv[1]).resolve(strict=True);q=json.loads(qpath.read_bytes())
assert q['kind']=='Elder_ClassicRs_DATA_recognition_continuation_request' and q['schema_version']==1
assert q['approved_for_one_bounded_attempt'] is True and q['new_Train'] is False
sys.path.insert(0,q['python_source'])
from Scripts.StructTrain.TimeLearner.native_evidence import require,load,load_json
from Scripts.StructTrain.TimeLearner.workflow_guard import LiveOutputBudget,check_workflow_state,monitor_failure,persist_monitor_failure
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_conversion,prepare_threshold,run as edit_native
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job,audit_run_manifest
from Scripts.StructTrain.TimeLearner.native_calibration_worker import _artifact_files
from Scripts.StructTrain.TimeLearner.native_process_policy import validate_policy
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import evaluation_job,calibration_route,frozen_binding
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold
from Scripts.StructTrain.TimeLearner import contained_process
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve

def write(path,value,maximum=2*M):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode();require(len(raw)<=maximum,'DATA_workflow_metadata_bound')
    with Path(path).open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
def bound(record):
    p=Path(record['path']);require(p.is_absolute() and p.resolve(strict=True)==p and
        not any(v.is_symlink()for v in(p,*p.parents))and file_record(p)==record,'DATA_workflow_bound_input_changed');return p
base=Path(q['execution_root']);metadata=Path(q['metadata']);dataout=Path(q['output']);archive=Path(q['archive_root'])
roots=[Path(p)for p in q['science_Root_scopes']];native_roots=[];native_lease=None;root_lease=None;volume_lease=None
active=None;active_budget=None;stop=threading.Event();errors=[];mutex=threading.RLock();begun=time.monotonic();request_record=file_record(qpath)
root_release_attempted=False
root=Reservations.open_existing(Path(q['root_volume_registry']));volume=Reservations.open_existing(Path(q['volume_registry']))
aux=Reservations.open_existing(Path(q['resource_registry']));phase_records={};completed=False;handoff=False
require(root.disk_only and root.disk_root==base and root.capacity==dict(disk_bytes=4*G),'DATA_workflow_Root_pool')
require(volume.disk_only and volume.disk_root==Path(q['data_root'])and volume.capacity==dict(disk_bytes=16*G),'DATA_workflow_Data2_pool')
require(aux.schema=='2'and not aux.managed_units and not aux.disk_only and
        aux.capacity==dict(slots=1,memory_bytes=10*G,disk_bytes=4*G),'DATA_workflow_aux_pool')
require(q['limits']['maximum_root_new_bytes']==512*M and q['limits']['maximum_total_data_bytes']==2*G and
        len(roots)==7 and len(set(roots))==7 and metadata in roots and
        all(not p.exists()and p.resolve(strict=False)==p for p in(*roots,dataout)),'DATA_workflow_fresh_scopes')
source=bound(q['source_DATA']);source_job_path=bound(q['source_job']);runtime_path=bound(q['runtime_manifest'])
bound(q['archive_marker']);bound(q['data_marker'])
require(load(Path(q['data_marker']['path']))['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3',
        'DATA_workflow_Data2_storage_identity')
bound(q['full299_audit']);bound(q['physical_projection']);bound(q['source_catalog']);bound(q['full299_catalog'])
audit=load(Path(q['full299_audit']['path']));projection=load(Path(q['physical_projection']['path']))['projection']
require(audit['fully_audited_raw_trials']==299 and audit['fully_audited_sampled_frames']==1074557 and
        audit['fully_audited_groups']==50 and audit['full_production_audit_return']['training_outcome']=='budget_exhausted'and
        audit['full_production_audit_return']['completed_boundary']is False and projection['output']==q['source_DATA']and
        projection['model_revision']==q['source_model_revision'],'DATA_workflow_full299_source_binding')
stimulus=load(bound(q['stimulus_source']));source_job=load(source_job_path)
require(source_job['sha256']==q['source_job_sha256']and source_job['configuration']['model']['initial_isi']==
        [0.01,0.08,0.16,0.24]and source_job['configuration']['model']['frequency_hz']==2000,
        'DATA_workflow_historical_source_job')
policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',
    memory_bytes=8*G,tasks=128,cooperative_capture=True);validate_policy(policy,q['limits']['evaluation_wall_seconds'])
def closed():
    return all(not(p/'process/contained/request.json').exists()or
        (p/'process/contained/owned-unit.json').is_file()and contained_process.inspect(p/'process/contained')['all_processes_closed']
        for p in native_roots)
def guard():
    check_workflow_state(errors,time.monotonic()-begun,q['limits']['maximum_whole_seconds'])
    require(file_record(qpath)==request_record,'DATA_workflow_request_changed')
    require(shutil.disk_usage(base).free>=16*G and shutil.disk_usage(q['data_root']).free>=32*G and
            shutil.disk_usage(archive).free>=16*G+2*q['limits']['maximum_archive_bytes']+320*M,
            'DATA_workflow_disk_floor')
    require(sum(_allocated_output_bytes(p)for p in roots if p.exists())<=512*M and
            (not dataout.exists()or _allocated_output_bytes(dataout)<=q['limits']['maximum_total_data_bytes']),'DATA_workflow_aggregate_output_bound')
    budget=active_budget
    if budget is not None:budget.measure()
def watch():
    while not stop.wait(5):
        try:
            guard()
            with mutex:
                for registry,lease in((root,root_lease),(volume,volume_lease),(aux,native_lease)):
                    if lease is not None:registry.heartbeat(lease['token'],ttl_seconds=600)
        except BaseException as error:
            record=monitor_failure(error,phase=str(active)if active is not None else 'workflow-boundary',elapsed_seconds=time.monotonic()-begun)
            with mutex:
                first=not errors
                if first:errors.append(record)
            if first:
                try:persist_monitor_failure(metadata/'first-monitor-failure.json',record)
                except BaseException as diagnostic_error:print('Could not retain first monitor failure: '+repr(diagnostic_error)+'; original='+repr(record),file=sys.stderr,flush=True)
            for p in native_roots:
                if(p/'process/contained/owned-unit.json').is_file():
                    try:contained_process.stop(p/'process/contained')
                    except BaseException:pass
            return
def edit(path,phase,threshold=None):
    require(phase=='threshold'and threshold is not None,'DATA_continuation_only_threshold_edit_allowed')
    guard();bound(file_record(path));gc.collect()
    require(q['limits']['maximum_whole_seconds']-(time.monotonic()-begun)>=3660,
            'DATA_workflow_edit_remaining_wall')
    name=q['job_id']+'-'+phase;controls=base/'requests'/name;inputs=base/'readbacks'/(name+'-inputs');out=base/'readbacks'/name
    require(all(p in roots for p in(controls,inputs,out)),'DATA_workflow_unclaimed_edit_scope')
    # The native edit has an unchanged 256MiB output cap. Reserve its entire
    # remaining allowance after the actual private carrier has been prepared.
    plan=dict(kind='timelearner_prepared_physical_'+('conversion'if threshold is None else'threshold')+'_plan',
        schema_version=1,source_data=file_record(path),runtime_manifest=q['runtime_manifest'],sdk_source=q['sdk_source'],
        python_source=q['python_source'],controls=str(controls),inputs=str(inputs),output=str(out),job_id=name)
    if threshold is None:plan.update(conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
    else:plan['threshold']=threshold
    planpath=metadata/(phase+'-plan.json');write(planpath,plan)
    (prepare_conversion if threshold is None else prepare_threshold)(planpath);gc.collect();guard()
    require(sum(_allocated_output_bytes(p)for p in roots if p.exists())+256*M+M<=512*M,
            'DATA_workflow_edit_remaining_Root_budget')
    native_roots.append(out);edit_native(controls,resource_registry=Path(q['resource_registry']))
    require(closed()and load(out/'terminal.json')['native_process_completed']is True,'DATA_workflow_edit_not_closed')
    model=out/'native/model.json';phase_records[phase]=dict(output=str(out),model=file_record(model),terminal=file_record(out/'terminal.json'))
    gc.collect();guard();return model
def evaluate(path,phase):
    global native_lease,active,active_budget
    guard();before=file_record(path);model=load(path);model_audit=audit_physical_model_data(model,frozen=True)
    require(q['limits']['maximum_whole_seconds']-(time.monotonic()-begun)>=q['limits']['evaluation_wall_seconds']+60,
            'DATA_workflow_evaluation_remaining_wall')
    job=evaluation_job(q,source_job,model,stimulus,phase);job_sha=job['sha256'];jp=dataout/(phase+'-job.json')
    write(jp,job,maximum=q['limits']['maximum_evaluation_job_bytes']);del model,job;gc.collect()
    out=dataout/phase;native_roots.append(out)
    require(_allocated_output_bytes(dataout)+q['limits']['maximum_evaluation_stage_bytes']<=q['limits']['maximum_total_data_bytes'],'DATA_continuation_remaining_whole_Data2_budget')
    resources=[dict(path=str(p),access=a)for p,a in((metadata,'write'),(Path(q['python_source']),'read'),
        (Path(q['sdk_source']),'read'),(runtime_path.parent,'read'),
        (Path(load(runtime_path)['executable']['path']).parent,'read'),(dataout,'read'),(path.parent,'read'))]
    from Scripts.StructTrain.TimeLearner.resource_reservations import coalesce_resource_requests
    native_lease=aux.reserve(q['job_id']+'-'+phase,coalesce_resource_requests(resources),ttl_seconds=600,
        demands=dict(slots=1,memory_bytes=q['limits']['controller_memory_bytes']+q['limits']['native_memory_bytes'],disk_bytes=0))
    write(metadata/(phase+'-resource-reservation.json'),dict(registry=str(aux.path),capacity=aux.capacity,lease=native_lease))
    active=out;active_budget=LiveOutputBudget(out,q['limits']['maximum_evaluation_stage_bytes'])
    def supervisor_guard(_state=None):guard()
    try:
        result=run_job('physical-model-evaluate',jp,path,runtime_path,out,q['limits']['evaluation_wall_seconds'],
            process_policy=policy,job_source_transport=TRANSPORT,monitor=supervisor_guard)
        require(closed(),'DATA_workflow_evaluation_group_not_closed');audit_run_manifest(out/'run-manifest.json')
        metrics=result['analysis']['metrics']
        require(result['execution']=='completed'and result['validity']=='valid'and result['job_sha256']==job_sha and
            result['analysis']['frozen_model_verified']and metrics['validity']=='valid'and metrics['data_only']and
            len(metrics['trials'])==8 and metrics['effective_threshold']==model_audit['effective_threshold']and
            file_record(path)==before,'DATA_workflow_evaluation_incomplete_or_source_changed')
        record=dict(output=str(out),model=before,job_sha256=job_sha,metrics=metrics,
            manifest=file_record(out/'run-manifest.json'));phase_records[phase]=record
        del result;gc.collect();guard();return record
    finally:
        if closed():
            with mutex:
                aux.release(native_lease['token'],note='Own frozen evaluation group closed; source DATA unchanged.')
                native_lease=None;active=None;active_budget=None
def sources():
    files={}
    for scope in roots:
        if not scope.exists():continue
        if scope in native_roots:paths=_artifact_files(scope)
        else:
            tree=list(scope.rglob('*'));require(not any(p.is_symlink()for p in tree),'DATA_workflow_scope_alias')
            paths=sorted(p for p in tree if p.is_file())
        for p in paths:
            require(not p.is_symlink(),'DATA_workflow_nonprimary_alias')
            files['Root/'+scope.name+'/'+p.relative_to(scope).as_posix()]=p
    for phase in('baseline','confirmation','frozen-test'):
        out=dataout/phase
        if out.exists():
            for p in _artifact_files(out):files['Data2/'+phase+'/'+p.relative_to(out).as_posix()]=p
        jp=dataout/(phase+'-job.json')
        if jp.exists():files['Data2/'+jp.name]=jp
    # Physical frozen inputs are streamed directly; they are never copied to
    # Root or executed from Data2. The shared parent attests full namespaces
    # and Git closures before/after. Include actual loaded mappings as bytes.
    for label,directory in(('Python',Path(q['python_source'])/'Scripts'),('CPP',Path(q['sdk_source']))):
        for p in directory.rglob('*'):
            if '.git'in p.relative_to(directory).parts:continue
            require(not p.is_symlink(),'DATA_workflow_source_namespace_alias')
            if p.is_file():files['source/'+label+'/'+p.relative_to(directory).as_posix()]=p
    runtime=load(runtime_path);runtime_records={}
    for record in[runtime['executable'],runtime['app_ini'],runtime['compiler'],*runtime['resolved_libraries']]:
        r={k:record[k]for k in('path','size','sha256')};runtime_records[r['path']]=r
    for out in native_roots:
        rows=load_json(out/'process/loaded-files.json');require(type(rows)is list and rows,'DATA_workflow_actual_loaded_files_missing')
        for record in rows:runtime_records[record['path']]=record
    require(sum(r['size']for r in runtime_records.values())<=256*M,'DATA_workflow_actual_runtime_bytes_bound')
    for i,record in enumerate(sorted(runtime_records.values(),key=lambda r:r['path'])):
        p=bound(record);files['runtime/'+str(i).zfill(3)+'-'+p.name]=p
    for key in('source_DATA','source_job','full299_audit','physical_projection','source_catalog','full299_catalog',
               'runtime_manifest','stimulus_source','pattern_source_proof'):
        files['source-binding/'+key+'.json']=bound(q[key])
    for key in('original_request','partial_catalogue','baseline_manifest','converted_DATA'):
        files['resume-source/'+key+'.json']=bound(q['resume_source'][key])
    files['source-binding/recognition-request.json']=qpath
    files['source-binding/science-child.py']=Path(__file__).resolve(strict=True)
    return files
def preflight_archive(records):
    # Match production tar metadata, including PAX path/linkpath headers and
    # padding, without reading or serializing any numerical model. Content
    # references have exactly the same preceding-regular ordering as Core.
    require(tarfile.DEFAULT_FORMAT==tarfile.PAX_FORMAT and tarfile.TarFile.format==tarfile.PAX_FORMAT,
            'DATA_workflow_tar_format_changed')
    total=0;written={}
    for name in sorted(records,key=lambda n:(records[n]['sha256'],n)):
        r=records[name];identity=(r['sha256'],r['size']);info=tarfile.TarInfo(name);info.size=r['size']
        if identity in written:info.type=tarfile.LNKTYPE;info.size=0;info.linkname=written[identity]
        else:written[identity]=name
        total+=len(info.tobuf(format=tarfile.PAX_FORMAT,encoding=tarfile.ENCODING,errors='surrogateescape'))
        total+=((info.size+511)//512)*512
    total=((total+1024+tarfile.RECORDSIZE-1)//tarfile.RECORDSIZE)*tarfile.RECORDSIZE
    # LZMA2 can emit incompressible chunks verbatim. A twofold envelope plus
    # 1MiB exceeds their control bytes and the single XZ stream framing.
    # This deliberately rejects borderline inventories BEFORE opening output.
    maximum=2*total+M
    require(maximum<=q['limits']['maximum_archive_bytes'],'DATA_workflow_prepack_worst_archive_bound')
    return dict(tar_bytes_with_PAX_padding_and_references=total,conservative_XZ_maximum_bytes=maximum)
try:
    guard()
    root_lease=root.reserve(q['job_id']+'-science-Root',[dict(path=str(p),access='write')for p in roots],
        ttl_seconds=600,demands=dict(disk_bytes=512*M))
    volume_lease=volume.reserve(q['job_id']+'-science-Data2',[dict(path=str(dataout),access='write')],
        ttl_seconds=600,demands=dict(disk_bytes=q['limits']['maximum_total_data_bytes']))
    metadata.mkdir();dataout.mkdir(parents=True)
    write(metadata/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),cgroup=Path('/proc/self/cgroup').read_text().strip()))
    write(metadata/'whole-output-reservations.json',dict(Root=root_lease,Data2=volume_lease))
    monitor=threading.Thread(target=watch,daemon=True);monitor.start()
    previous=load(bound(q['resume_source']['original_request']));bound(q['resume_source']['partial_catalogue'])
    partial=load(Path(q['resume_source']['partial_catalogue']['path']))
    require(partial['baseline_complete_observations']==8 and partial['native_jobs_closed']==2 and not partial['frozen_Test_complete']and partial['all_primary_source_bytes_unchanged'],'DATA_continuation_partial_archive_invalid')
    data=bound(q['resume_source']['converted_DATA']);old_manifest_path=bound(q['resume_source']['baseline_manifest'])
    audit_run_manifest(old_manifest_path);manifest=load(old_manifest_path)
    require(manifest['execution']=='completed'and manifest['validity']=='valid'and manifest['analysis']['frozen_model_verified'],'DATA_continuation_baseline_invalid')
    baseline=dict(output=str(old_manifest_path.parent),model=file_record(data),job_sha256=manifest['job_sha256'],metrics=manifest['analysis']['metrics'],manifest=file_record(old_manifest_path))
    require(len(baseline['metrics']['trials'])==8 and baseline['metrics']['effective_threshold']==100,'DATA_continuation_baseline_identity')
    phase_records['reused-baseline']=baseline
    write(metadata/'reused-baseline.json',dict(original_baseline=baseline,partial_catalogue=q['resume_source']['partial_catalogue'],new_Train=False,new_conversion=False,new_baseline=False))
    baseline_model=load(data);baseline_job=evaluation_job(previous,source_job,baseline_model,stimulus,'baseline')
    require(baseline_job['sha256']==baseline['job_sha256'],'DATA_workflow_baseline_reconstruction_changed')
    proposal=propose_physical_same_matrix_threshold(Path(baseline['output'])/'native',baseline_job,baseline_model)
    del baseline_model,baseline_job;gc.collect();write(metadata/'threshold-proposal.json',proposal)
    route=calibration_route(proposal,baseline['metrics']['effective_threshold']);write(metadata/'calibration-route.json',route)
    candidate=edit(data,'threshold',route['selected_threshold'])if route['threshold_candidate_created']else data
    frozen_record=file_record(candidate)
    confirmation=evaluate(candidate,'confirmation')if route['threshold_candidate_created']else None
    test=evaluate(candidate,'frozen-test');require(file_record(candidate)==frozen_record,'DATA_workflow_frozen_DATA_changed')
    chosen_model=load(candidate);reference_phase='confirmation'if confirmation is not None else'baseline';reference=confirmation or baseline
    reference_job=evaluation_job(q if confirmation is not None else previous,source_job,chosen_model,stimulus,reference_phase)
    test_job=evaluation_job(q,source_job,chosen_model,stimulus,'frozen-test')
    require(reference_job['sha256']==reference['job_sha256']and test_job['sha256']==test['job_sha256'],
        'DATA_workflow_actual_frozen_jobs_changed')
    measured=frozen_binding(dict(job=reference_job,model=chosen_model,metrics=reference['metrics']),
        dict(job=test_job,model=chosen_model,metrics=test['metrics']),reference_phase=reference_phase)
    del chosen_model,reference_job,test_job;gc.collect();require(closed(),'DATA_workflow_final_group_not_closed')
    for record in(q['source_DATA'],q['source_job'],q['runtime_manifest'],q['full299_audit'],q['physical_projection']):bound(record)
    terminal=dict(kind='Elder_ClassicRs_actual_audited_DATA_frozen_Test',schema_version=1,execution='completed',
        validity='valid',source_Train_outcome='budget_exhausted',source_completed_boundary=False,
        source_full299_catalog=q['full299_catalog'],source_DATA=q['source_DATA'],source_model_revision=q['source_model_revision'],
        source_job=q['source_job'],frozen_DATA=frozen_record,baseline_counts=baseline['metrics']['pooled_counts'],
        calibration_route=route,actual_confirmation_complete=confirmation is not None,frozen_Test_complete=True,
        new_Train=False,new_conversion=False,new_baseline=False,reused_baseline_manifest=q['resume_source']['baseline_manifest'],partial_source_archive=q['resume_source']['partial_catalogue'],training_certificate_transferred=False,calibration_confirmed=False,**measured)
    write(metadata/'terminal.json',terminal);guard();completed=True
    inventory=sources();before={name:file_record(p)for name,p in inventory.items()}
    require(sum(r['size']for r in before.values())<=q['limits']['maximum_source_bundle_input_bytes'],
        'DATA_workflow_bundle_input_bound')
    require(len(inventory)<=16384,'DATA_workflow_bundle_member_bound')
    archive_bound=preflight_archive(before)
    # This is a data-only streaming NAS output under the parent's real NAS lock.
    # No compressed duplicate consumes the 1GiB Data2 calculation-data claim.
    pack=archive/'staging'/(q['job_id']+'-portable')
    bundle=create_native_bundle(inventory,pack,dictionary_bytes=8*M,deduplicate_content=True)
    require(bundle['archive_bytes']<=q['limits']['maximum_archive_bytes'],'DATA_workflow_archive_bound')
    refs={}
    for key,p in(('primary',pack/'primary.tar.xz'),('bundle',pack/'bundle.json')):
        guard();r=file_record(p);ref=store(p,archive);reread=file_record(resolve(ref,archive))
        require(all(reread[k]==r[k]for k in('sha256','size')),
            'DATA_workflow_CAS_readback_changed');refs[key]=ref
    require({name:file_record(p)for name,p in sources().items()}==before and closed(),'DATA_workflow_archive_source_changed')
    catalogue=dict(kind='Elder_ClassicRs_actual_audited_DATA_frozen_Test_catalogue',schema_version=1,
        producer_request=request_record,terminal=terminal,primary=refs,bundle_members=len(bundle['members']),
        raw_bytes=bundle['expanded_bytes'],phase_records=phase_records,all_owned_native_groups_closed=True,
        archive_preflight=archive_bound,
        portable_primary_source_inventory_verified=True,archive_CAS_SHA_readback_verified=True,
        independent_bundle_stream_readback_pending=True,native_group_count=len(native_roots),source_archives_unchanged=True,
        parent_control_capsule_archival_pending=True,global_NAS_quantity=False,
        calibration_certificate_transferred=False,independent_evaluation=False,scientific_verdict=None)
    catalogue_path=archive/q['catalogue_relative'];write(catalogue_path,catalogue)
    require(load(catalogue_path)==catalogue,'DATA_workflow_catalogue_readback_changed')
    catalogue_ref=store(catalogue_path,archive);original=file_record(catalogue_path);reread=file_record(resolve(catalogue_ref,archive))
    require(all(original[k]==reread[k]for k in('size','sha256')),'DATA_workflow_catalogue_CAS_readback_changed')
    stop.set();monitor.join(15);require(not errors and closed(),'DATA_workflow_final_guard_failed')
    note=json.dumps(dict(kind='DATA_workflow_archived_handoff',catalogue=catalogue_ref),separators=(',',':'))
    require(len(note)<=1024,'DATA_workflow_release_note_bound')
    volume.release(volume_lease['token'],note=note);volume_lease=None
    root_release_attempted=True
    root.release(root_lease['token'],note=note);root_lease=None;handoff=True
except BaseException as error:
    if metadata.exists()and not handoff and not root_release_attempted:
        write(metadata/'failure.json',dict(error=type(error).__name__,reason=str(error),traceback=traceback.format_exc(),
            partial_science_preserved=True,no_automatic_Train_or_Test_retry=True,quantity_ownership_retained=True))
    raise
finally:
    stop.set()
    if 'monitor'in globals():monitor.join(15)
    # Unknown/failed publication leaves the real whole-output claims held.
    # The parent separately closes only its exact owned controller/native graph.
