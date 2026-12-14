"""Read one durable cohort archive through the qualified full local reader.

The caller supplies the Git-qualified560 reader context and the separately
bounded worker. No model execution, threshold selection or resource release.
Sealing and quantity settlement remain explicit caller responsibilities.
"""
from pathlib import Path
import inspect
import json
import io
import time
import traceback
import importlib.util
import sys
from contextlib import redirect_stdout
from types import SimpleNamespace
from p8_peer_closed_transport import read,record,save
import p8_cohort_case_archive as contract


def need(value,reason):
    if not value:raise ValueError('p8_cohort_independent_reading_'+reason)


def validate_allocation(allocation,pointer):
    need(allocation is not None,'original_allocation_exists')
    state=allocation['state']
    need(state in ('reserved','committed'),'no_unknown_allocation_state')
    if state=='committed':
        need(allocation['actual']==pointer['total_bytes'] and json.loads(allocation['closure_record'])==pointer,
            'retry_reuses_exact_verified_committed_closure')
    return state


def load_reader_context(directory,records):
    """Install the exact declared full-reader closure after checking all bytes.

    records must come from the caller's Git-qualified source inventory. Validate
    the complete inventory before changing canonical module bindings. The SDK
    package root must already be installed by the contained worker bootstrap.
    """
    directory=Path(directory).resolve(strict=True);sys.dont_write_bytecode=True
    modules=[('Scripts.StructTrain.TimeLearner.model_identity','model_identity'),
        *[('Scripts.StructTrain.AxoneTimeLearner.'+n,n) for n in ('joint_calibration_observation',
            'joint_calibration_series','framed_artifacts','durable_arbor_store_reading',
            'native_threshold_proposal_reading','native23_calibration_reading','durable_store_case_reading')],
        *[('Scripts.StructTrain.TimeLearner.'+n,n) for n in ('native_evidence','probe_diagnostics')],
        *[(n,n) for n in ('p8_scientific_artifact_reading','p8_streaming_calibration_reading',
            'p8_scientific_dense_reading','p8_peer_store_relocation','p8_scientific_parent_reading',
            'p8_local_feedback_reading','p8_local_batch_reading','p8_local_journal_reading','p8_local_train_reading')]]
    need(set(records)=={leaf+'.py' for _,leaf in modules},'complete_exact_19_module_reader_closure')
    for _,leaf in modules:
        path=directory/(leaf+'.py')
        need(not path.is_symlink() and record(path)==records[path.name],'every_qualified_reader_byte_before_import')
    sys.path.insert(0,str(directory));loaded={}
    for canonical,leaf in modules:
        spec=importlib.util.spec_from_file_location(canonical,directory/(leaf+'.py'))
        module=importlib.util.module_from_spec(spec);sys.modules[canonical]=module;spec.loader.exec_module(module)
        loaded[leaf]=module
    parent=loaded['p8_scientific_parent_reading'];local=loaded['p8_local_train_reading']
    need(local.PhysicalTrainStream is parent.PhysicalTrainStream,'one_actual_common_physical_reader_class')
    signature=inspect.signature(local.LocalTrainStream.__init__).parameters
    need(signature['report_schema_profile'].default=='current_sequential_v1' and
        signature['capture_metadata_profile'].default=='current_P8_full_native_events_v1','current_local_context_no_legacy_fallback')
    return parent


def seal_and_account(primary,*,data_root,sealer,pool,archive_contract=contract):
    """Verify complete bytes before settling the original ticket, exactly once.

    A reader retry may reuse an identical committed pointer. It never releases
    an allocation on process age and never issues a replacement reservation.
    """
    from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
    primary=Path(primary).resolve(strict=True);data_root=Path(data_root).resolve(strict=True)
    need(primary.parent==data_root/'NativeChecks','canonical_authoritative_case_location')
    binding=archive_contract.bindings(primary/'cohort-binding.json');expected=binding['cases'][primary.name]
    ticket_path=data_root/'Reservations/MainDisk'/(primary.name+'.json')
    ticket=read(ticket_path);admission=expected['admission']['central_capacity_admission']
    need(ticket==admission['ticket'] and record(ticket_path)==admission['ticket_record'] and
        Path(ticket['registry_directory'])==pool.directory and ticket['reserved_bytes']==8*1024**3,
        'original_active_or_identically_settled_ticket')
    args=dict(data_root=data_root,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
        maximum_bytes=8*1024**3,maximum_files=50000)
    pointer_path=data_root/'Seals'/primary.name/'pointer.archive.json'
    with exclusive_dispatch(data_root/'Locks'/('cohort-reading-'+primary.name+'.lock')):
        with redirect_stdout(io.StringIO()):
            if not pointer_path.exists():
                sealer.seal(SimpleNamespace(**args,attempt=primary,role='native',seal_id=primary.name))
            sealer.verify(SimpleNamespace(**args,verify_pointer=pointer_path))
        pointer=read(pointer_path)
        need(pointer['status']==archive_contract.terminal(primary) and pointer['attempt_relative']=='NativeChecks/'+primary.name,
            'same_full_closed_case_and_verified_pointer')
        with pool.transaction() as db:
            allocation=db.execute('SELECT state,actual,closure_record FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
            state=validate_allocation(allocation,pointer)
        if state=='reserved':
            pool.admit(ticket_path,case_id=expected['case_id'],root_commit=ticket['root_commit'],
                storage_id=ticket['storage_id'],minimum_bytes=8*1024**3)
            settlement=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
            need(settlement['exceeded_reservation'] is settlement['over_capacity'] is False,'settlement_within_existing_quantity')
        else:need(state=='committed','no_unknown_allocation_state')
    return dict(complete=True,pointer=dict(path=str(pointer_path),**record(pointer_path)),
        quantity_settled=True,existing_commit_reused=state=='committed',new_reservations_created=False,
        scientific_data_semantics_attested=False)


def read_case(primary,output,*,parent_reader):
    primary=Path(primary).resolve(strict=True);output=Path(output).resolve(strict=True)
    need(output.is_dir() and not output.is_symlink() and not output.is_junction(),'private_existing_output')
    need(not output.is_relative_to(primary) and not primary.is_relative_to(output),'reading_cannot_modify_primary')
    # read_parent imports this class by its canonical module name. Reject an
    # accidentally installed legacy fixture profile before opening any data.
    from p8_local_train_reading import LocalTrainStream
    parameters=inspect.signature(LocalTrainStream.__init__).parameters
    need(parameters['report_schema_profile'].default=='current_sequential_v1' and
        parameters['capture_metadata_profile'].default=='current_P8_full_native_events_v1',
        'qualified_current_local_profiles_required')
    status=contract.terminal(primary)
    need(status['publication_record_durable'] is True and status['original_scientific_owner_closed'] is True,
        'actual_durable_closed_scientific_case')
    save(output/'closed-archive-status.json',status)
    need(status['positive_closed_Native_evidence_complete'] is True,
        'incomplete_capture_is_retained_but_not_scientifically_accepted_or_replayed')
    binding=contract.bindings(primary/'cohort-binding.json');expected=binding['cases'][primary.name]
    configuration=primary/'inputs/runtime-case.json';condition=read(configuration)
    need(record(configuration)=={k:expected['admission']['runtime_case'][k] for k in ('bytes','sha256')},
        'same_exact_published_original_configuration')
    # Cal store references retain the producer's original absolute location.
    # The qualified relocation auditor checks the preserved bytes; nothing in
    # the archive is rewritten to suit the reading machine.
    original=Path(expected['origin_primary'])/'native-gate/native/P8ScientificCalStore'
    reading=parent_reader.read_parent(primary/'native-gate/native/P8ScientificTrainCal',condition,output,
        original_store_root=str(original))
    need(reading['whole_TrainCal_data_semantics_read'] is True and reading['case_id']==expected['case_id'] and
        reading['models_executed'] is reading['independent_Test_performed'] is reading['full_P8_accepted'] is False,
        'full_TrainCal_read_without_unearned_Test_or_program_completion')
    save(output/'independent-whole-TrainCal-reading.json',reading)
    need(contract.terminal(primary)==status,'entire_archive_status_unchanged_after_reading')
    return dict(complete=True,case_id=expected['case_id'],attempt_id=expected['attempt_id'],
        whole_TrainCal_semantics_read=True,training=reading['training'],calibration=reading['calibration'],
        Cal_dense_scalars=reading['Cal_dense_scalars'],models_executed=False,
        threshold_selected_by_reader=False,independent_Test_still_required=True,
        native_cold_import_still_required=True,seal_and_quantity_must_be_verified_separately=True,full_P8_accepted=False)


def read_published_cases(*,data_root,output,binding_path,sealer,pool,parent_reader,
                         maximum_wait_seconds,poll_seconds=2.):
    """Consume ready archives without waiting for the first declared model.

    Must run in a separately admitted, bounded server worker with the current
    qualified reader modules. This function starts no processes and performs
    no automatic retry of a failed reading or scientific model.
    """
    need(type(maximum_wait_seconds) in (int,float) and 0<maximum_wait_seconds<=604800,'bounded_wait')
    need(type(poll_seconds) in (int,float) and .25<=poll_seconds<=10,'bounded_poll')
    data_root=Path(data_root).resolve(strict=True);output=Path(output).resolve(strict=True)
    need(not output.is_relative_to(data_root/'NativeChecks'),'reader_outputs_outside_scientific_archives')
    binding=contract.bindings(binding_path)
    pending=dict(binding['cases']);finished=[];failed=[];deadline=time.monotonic()+maximum_wait_seconds
    while pending and time.monotonic()<deadline:
        for attempt,expected in list(pending.items()):
            primary=data_root/'NativeChecks'/attempt
            if not (primary/'case-publication.json').is_file():continue
            # A complete marker is last-written, but its exclusive-create JSON
            # may still be flushing. Only that transient parse failure waits.
            try:marker=read(primary/'case-publication.json')
            except json.JSONDecodeError:continue
            need(marker['attempt_id']==attempt and marker['case_id']==expected['case_id'],'exact_ready_case_marker')
            directory=output/attempt;directory.mkdir(exist_ok=False)
            value=dict(case_id=expected['case_id'],attempt_id=attempt,complete=False,models_executed=False,
                full_P8_accepted=False,independent_Test_still_required=True)
            try:
                value['accounting']=seal_and_account(primary,data_root=data_root,sealer=sealer,pool=pool)
                value['reading']=read_case(primary,directory,parent_reader=parent_reader)
                value['complete']=True;finished.append(attempt)
            except Exception:value['error']=traceback.format_exc();failed.append(attempt)
            save(directory/'case-reader-result.json',value)
            del pending[attempt]
        if pending:time.sleep(min(poll_seconds,max(0.,deadline-time.monotonic())))
    result=dict(complete=not pending and not failed,finished=finished,failed=failed,
        pending_not_read=list(pending),models_executed=False,model_replays_performed=0,
        reading_retries_performed=0,independent_Test_performed=False,full_P8_accepted=False)
    save(output/'cohort-reader-result.json',result)
    return result
