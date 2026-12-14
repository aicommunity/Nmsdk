"""Whole closed-case transport, sealing and numerical reading; no simulation."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from types import SimpleNamespace

from p8_peer_closed_transport import read,record,ref,inventory,copy_new,save

GIB=1024**3
ARCHIVE_ID='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def need(value,reason):
    if not value:raise ValueError('p8_activity_publication_'+reason)


def copy_complete(source,destination):
    """Copy every ordinary file and verify the producer before and after."""
    source=Path(source).resolve(strict=True);destination=Path(destination)
    need(not destination.exists() and not destination.is_relative_to(source),'fresh_distinct_archive_copy')
    before,total=inventory(source,8*GIB,50000);destination.mkdir(parents=True,exist_ok=False)
    for name,value in before.items():copy_new(source/name,destination/name,value)
    after,after_total=inventory(source,8*GIB,50000);copied,copied_total=inventory(destination,8*GIB,50000)
    need(before==after==copied and total==after_total==copied_total,'all_source_and_copy_bytes_preserved')
    return dict(complete=True,files=len(before),total_bytes=total,source_changed=False,models_executed=False)


def seal_and_settle(primary,*,data_root,sealer,contract,pool):
    primary=Path(primary).resolve(strict=True);data_root=Path(data_root).resolve(strict=True)
    need(primary.parent==data_root/'NativeChecks','canonical_complete_closed_archive')
    binding=contract.bindings(primary/'activity-binding.json')
    expected=next(r for r in binding['cases'] if r['attempt_id']==primary.name)
    a=expected['admission'];ticket_path=data_root/'Reservations/MainDisk'/(primary.name+'.json')
    ticket=read(ticket_path)
    need(ticket==a['central_capacity_admission']['ticket'] and
         record(ticket_path)==a['central_capacity_admission']['ticket_record'] and
         Path(ticket['registry_directory'])==pool.directory,'same_original_ticket_and_registry')
    args=dict(data_root=data_root,archive_id=ARCHIVE_ID,maximum_bytes=8*GIB,maximum_files=50000)
    pointer_path=data_root/'Seals'/primary.name/'pointer.archive.json'
    with redirect_stdout(io.StringIO()):
        if not pointer_path.exists():sealer.seal(SimpleNamespace(**args,attempt=primary,role='native',seal_id=primary.name))
        sealer.verify(SimpleNamespace(**args,verify_pointer=pointer_path))
    pointer=read(pointer_path);status=contract.terminal(primary)
    need(pointer['status']==status and pointer['attempt_relative']=='NativeChecks/'+primary.name,
         'whole_archive_and_status_verified')
    with pool.transaction() as db:
        allocation=db.execute('SELECT state,actual,closure_record FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
        need(allocation is not None,'original_allocation_exists');state=allocation['state']
        if state=='committed':need(allocation['actual']==pointer['total_bytes'] and
            json.loads(allocation['closure_record'])==pointer,'same_existing_committed_pointer')
    if state=='reserved':
        pool.admit(ticket_path,case_id=expected['case_id'],root_commit=ticket['root_commit'],
            storage_id=ticket['storage_id'],minimum_bytes=8*GIB)
        settled=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
        need(settled['exceeded_reservation'] is settled['over_capacity'] is False,'original_quantity_not_exceeded')
    else:need(state=='committed','no_unknown_allocation_state')
    with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**args,verify_pointer=pointer_path))
    return dict(complete=True,case_id=expected['case_id'],attempt_id=primary.name,archive=str(primary),
        archive_pointer=ref(pointer_path),status=status,quantity_settled=True,existing_commit_reused=state=='committed',
        Native_replayed=False,new_claims_created=False,new_reservations_created=False,scientific_reading_complete=False)


def prepare_archive(source,*,data_root,binding_path,contract):
    """Transport an actual closed production primary before sealing it.

    The binding must already be published/pinned. No process closure is
    inferred: both actors are checked by the same strict contract before a
    copied archive can be sealed. Original source context is never rebuilt.
    """
    source=Path(source).resolve(strict=True);data_root=Path(data_root).resolve(strict=True)
    binding=contract.bindings(binding_path)
    expected=next(r for r in binding['cases'] if r['attempt_id']==source.name)
    need(Path(expected['origin_primary'])==source,'specific_original_primary')
    contract.immutable_scope(source,expected,diagnostic_probe=binding.get('profile')=='archive_probe')
    from p8_peer_closed_transport import closed_actor
    closed_actor(source/'owned-job',contract.actor(expected['owner_identity']),contract.OWNER)
    closed_actor(source/'native-gate/process',contract.actor(expected['native_identity']),contract.NATIVE)
    destination=data_root/'NativeChecks'/source.name
    copied=copy_complete(source,destination)
    bound=destination/'activity-binding.json'
    if bound.exists():need(record(bound)==record(binding_path),'same_already_copied_binding')
    else:copy_new(binding_path,bound,record(binding_path))
    need((destination/'execution-context/source.json').is_file(),'actual_original_source_context_required')
    manifest=read(destination/'runtime.json');runtime=destination/'retained-runtime';runtime.mkdir(exist_ok=True)
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    verify_runtime(manifest)
    for row in [manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries'],*manifest['runtime_auxiliary_files'].values()]:
        target=runtime/Path(row['path']).name;expected_record=dict(bytes=row['size'],sha256=row['sha256'])
        if target.exists():need(record(target)==expected_record,'same_already_retained_asset')
        else:copy_new(row['path'],target,expected_record)
    status=contract.terminal(destination)
    return dict(complete=True,archive=str(destination),copy=copied,status=status,Native_replayed=False)


def read_published(primary,output,*,publication,data_root,sealer,contract,row,source_raw,parent_reader):
    """Read all actual Train/Cal windows; retain closed failures separately."""
    primary=Path(primary).resolve(strict=True);output=Path(output).resolve(strict=True)
    need(output.is_dir() and not output.is_relative_to(primary) and not primary.is_relative_to(output),
         'independent_output_outside_archive')
    pointer_path=Path(publication['archive_pointer']['path'])
    need(publication['complete'] is publication['quantity_settled'] is True and
         publication['Native_replayed'] is False and Path(publication['archive'])==primary and
         record(pointer_path)=={k:publication['archive_pointer'][k] for k in ('bytes','sha256')},'exact_published_archive')
    args=dict(data_root=Path(data_root),archive_id=ARCHIVE_ID,maximum_bytes=8*GIB,maximum_files=50000)
    with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**args,verify_pointer=pointer_path))
    status=contract.terminal(primary);need(status==publication['status'],'same_complete_closed_status')
    result=dict(workflow_complete=True,closed_case_accounted=True,data_semantics_complete=False,
        status=status,Native_executed=False,independent_Test_performed=False,full_P8_accepted=False)
    if status['full_numeric_TrainCal_reading_eligible']:
        need(parent_reader is not None and row is not None and source_raw is not None,'qualified_full_scientific_reader_required')
        binding=contract.bindings(primary/'activity-binding.json')
        expected=next(r for r in binding['cases'] if r['attempt_id']==primary.name)
        from p8_activity_semantics import read_activity_parent
        original=str(Path(expected['origin_primary'])/'native-gate/native/P8ScientificCalStore')
        reading=read_activity_parent(primary/'native-gate/native/P8ScientificTrainCal',row,source_raw,
            read(primary/'inputs/runtime-case.json'),output,parent_reader=parent_reader,original_store_root=original)
        save(output/'full-TrainCal-reading.json',reading)
        result.update(data_semantics_complete=True,full_reading=ref(output/'full-TrainCal-reading.json'))
    else:result['closed_negative_or_diagnostic_without_numeric_acceptance']=True
    with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**args,verify_pointer=pointer_path))
    save(output/'reading-status.json',result)
    return result
