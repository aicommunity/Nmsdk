"""Copy closed600/601 cases independently; never replay Native or free tickets.

Each last-written case-publication.json commits a fixed, bounded file set.
The model-free publisher may remain alive to await other independent cases.
Its complete origin byte check is retained separately from data interpretation.
"""
import ctypes
import os
from pathlib import Path
import shutil
import sys
import time
import traceback

from p8_peer_closed_transport import read,record,ref,save,inventory,copy_new,closed_actor
import p8_cohort_case_archive as archive

GIB=1024**3
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BINDING_WORKSPACE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/cohort-execution-bindings-v1/cohort600601-bindings.json'


def need(value,reason):
    if not value:raise ValueError('p8_cohort_case_publication_'+reason)


def initialize(ctx,support):
    own,_=ctx.declaration();raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BINDING_WORKSPACE)
    path=ctx.own/'cohort600601-bindings.json'
    if path.exists():need(path.read_bytes()==raw,'same_existing_binding')
    else:
        with path.open('xb') as stream:stream.write(raw)
    return own,archive.bindings(path),path


def shared(ctx,support):
    failures=[]
    for candidate in ([str(D)] if ctx.node=='AQUA3060' else [r'Y:\Nmsdk-AxoneTimeLearner-Data',r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data']):
        root=Path(candidate)
        try:
            need(record(root/'archive.root.json')==dict(bytes=417,
                sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),'identified_archive')
            return root
        except Exception as error:failures.append(dict(path=candidate,error=repr(error)))
    raise ValueError('cohort_shared_archive_unavailable '+repr(failures))


def origin_modules(primary):
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    path=primary/'native-gate/process/loaded-files.json';value=dict(complete=False,all_origin_module_bytes_match=False,
        models_executed=False,files=[],issues=[])
    try:
        rows=read(path);need(type(rows) is list and 1<=len(rows)<=128,'bounded_actual_module_roster')
        value['files']=rows
        for row in rows:need(file_record(Path(row['path']))==row,'actual_origin_module_bytes_'+Path(row['path']).name)
        value.update(complete=True,all_origin_module_bytes_match=True)
    except Exception as error:value['issues'].append(dict(type=type(error).__name__,reason=str(error)))
    return value


def publish_case(ctx,support,binding,binding_path,expected,root,*,contract=archive):
    primary=Path(expected['origin_primary']);node=binding['nodes'][ctx.node]
    need(expected['execution_node']==ctx.node,'only_own_host_origin')
    owner=closed_actor(primary/'owned-job',contract.actor_expected(expected['owner_identity']),contract.OWNER_LIMITS)
    marker=read(primary/'closed-controller.json')
    need(marker['complete'] is True and marker['actual_closed_owner']==owner['result'],'scientific_child_really_closed')
    contract.claim_scope(primary,expected,node)
    realm=getattr(contract,'CLAIM_REALM','P8PrivateTrainCal')
    permanent=root/'PrimaryClaims'/realm/expected['physical_execution_sha256']/'first-native-claim.json'
    need(record(permanent)==record(primary/'first-native-claim.json'),'original_permanent_first_claim_unchanged')
    rows,total=inventory(primary,6*GIB,48000)
    target=root/'NativeChecks'/expected['attempt_id'];need(not target.exists(),'fresh_case_archive_no_implicit_retry')
    need(shutil.disk_usage(root).free>=64*GIB+8*GIB,'central_disk_headroom_before_copy')
    manifest=read(primary/'runtime.json')
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    verify_runtime(manifest);need(source_closure(support.SDK)==manifest['source_closure'],'unchanged_original_execution_SDK')
    module_reading=origin_modules(primary)
    target.mkdir(exist_ok=False)
    for name,value in rows.items():copy_new(primary/name,target/name,value)
    copy_new(binding_path,target/'cohort-binding.json',contract.BINDING_RECORD)
    for name,value in node['parent_files'].items():
        copy_new(Path(node['parent_origin'])/name,target/'cohort-evidence'/name,value)
    assets=[manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries'],*manifest['runtime_auxiliary_files'].values()]
    need(len(assets)==len({Path(r['path']).name.casefold() for r in assets})==20 and
        sum(r['size'] for r in assets)<=512*1024**2,'bounded_twenty_original_runtime_assets')
    for row in assets:copy_new(row['path'],target/'retained-runtime'/Path(row['path']).name,dict(bytes=row['size'],sha256=row['sha256']))
    save(target/'origin-module-reading.json',module_reading)
    ownership=support.load('P8_case_publisher_current_owner',ctx.own/'p8_private_claim_ownership.py')
    observation=ownership.current_owner(ctx.job,ctx.entry,ctx.protocol['limits'])
    publication_context=target/'publication-context';publication_context.mkdir(exist_ok=False)
    source=read(ctx.own/'source.json')
    for name in [r['name'] for r in source['files']]+['source.json','protocol.json','source-packet-verification.json']:
        copy_new(ctx.own/name,publication_context/name,record(ctx.own/name))
    for name in ('owned-process.json','request.json','limits-before-exec.json'):
        copy_new(ctx.job/name,publication_context/'publisher-job'/name,record(ctx.job/name))
    need(inventory(primary,6*GIB,48000)==(rows,total),'closed_origin_unchanged_after_full_copy')
    copied,copied_bytes=inventory(target,8*GIB,49999)
    receipt=dict(complete=True,kind='axone_P8_cohort_case_publication',schema_version=1,
        case_id=expected['case_id'],attempt_id=expected['attempt_id'],original_primary=str(primary),execution_node=ctx.node,
        producer_root=source['root_commit'],producer_bin=source['bin_commit'],files=copied,total_bytes=copied_bytes,
        publisher_original_current_observation=observation,publisher_still_live_at_copy=True,
        aggregate_parent_exit_not_inferred=True,Native_executed=False,new_claims_created=False,
        new_reservations_created=False,scientific_completion_attested=False)
    candidate=contract.terminal(target,publication=receipt)
    save(target/'case-publication.json',receipt)
    status=contract.terminal(target)
    need(status['publication_record_durable'] is True and
        status['positive_closed_Native_evidence_complete']==candidate['positive_closed_Native_evidence_complete'],
        'same_validated_candidate_and_durable_case')
    return dict(case_id=expected['case_id'],attempt_id=expected['attempt_id'],authoritative_target=str(D/'NativeChecks'/expected['attempt_id']),
        publication=ref(target/'case-publication.json'),status=status,original_files=len(rows),original_bytes=total,
        scientific_TrainCal_semantics_read=False,seal_quantity_and_independent_reading_still_required=True)


def watch_cases(ctx,support,binding,*,contract=archive,binding_filename='cohort600601-bindings.json'):
    """Retain exact process handles; absence/timeouts never authorize replay."""
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    windows=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenProcess
    opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];opening.restype=ctypes.c_void_p
    watched=[]
    try:
        for expected in binding['cases'].values():
            if expected['execution_node']!=ctx.node:continue
            primary=Path(expected['origin_primary']);identity=read(primary/'owned-job/owned-process.json')
            need(contract.actor_expected(identity)==contract.actor_expected(expected['owner_identity']),'one_original_case_owner_before_wait')
            handle=None
            if not (primary/'owner.json').exists():
                handle=opening(0x1000|0x100000,False,identity['pid'])
                if not handle:
                    need((primary/'owner.json').exists(),'owner_missing_without_closed_receipt_no_replay_authority')
                else:
                    try:need(windows.identity(handle)['creation_filetime']==identity['creation_filetime'],'PID_reuse_before_wait')
                    except Exception:windows.close(handle);raise
            watched.append(dict(expected=expected,primary=primary,handle=handle,first_signal=None))
        deadline=time.monotonic()+ctx.protocol['maximum_wait_seconds'];root=shared(ctx,support);results=[];failures=[]
        while watched:
            need(time.monotonic()<deadline,'bounded_wait_exhausted_without_restart_authority')
            for row in list(watched):
                owner=row['primary']/'owner.json';marker=row['primary']/'closed-controller.json'
                if owner.exists() and marker.exists():
                    try:
                        need(read(owner)['all_processes_closed'] is True and read(marker)['complete'] is True,'complete_closed_child_marker')
                    except (OSError,ValueError):continue # Exclusive-create JSON may still be flushing.
                    try:
                        result=publish_case(ctx,support,binding,ctx.own/binding_filename,row['expected'],root,contract=contract)
                        save(ctx.out/(row['expected']['attempt_id']+'-publication.json'),result);results.append(result)
                    except Exception:failures.append(dict(case_id=row['expected']['case_id'],error=traceback.format_exc(),Native_replayed=False))
                    if row['handle']:windows.close(row['handle']);row['handle']=None
                    watched.remove(row);continue
                if row['handle']:
                    status=windows.wait(row['handle'],0);need(status in (0,258),'actual_retained_handle_wait')
                    if status==0:
                        if row['first_signal'] is None:row['first_signal']=time.monotonic()
                        if time.monotonic()-row['first_signal']>=120:
                            failures.append(dict(case_id=row['expected']['case_id'],reason='closed_case_marker_missing_after_signal',Native_replayed=False))
                            windows.close(row['handle']);row['handle']=None;watched.remove(row)
            if watched:time.sleep(1.)
        return dict(complete=not failures,publications=results,failures=failures,Native_replayed=False)
    finally:
        for row in watched:
            if row['handle']:windows.close(row['handle'])
