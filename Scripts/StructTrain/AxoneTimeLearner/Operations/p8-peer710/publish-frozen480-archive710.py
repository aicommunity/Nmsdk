"""Publish the one closed707 archive; never execute or retry a model."""
from contextlib import redirect_stdout
import ctypes
import io
import json
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer710-source-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_frozen480_archive as contract
import p8_private_claim_ownership as ownership
from p8_peer_closed_transport import read,record,ref,copy_new,save,inventory,closed_actor
from p8_activity_publication import copy_complete
P=read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_frozen_Evaluation_case_publisher' and P['variant']=='standalone480' and
    P['node']=='AQUA3060' and all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed',
    'new_tickets_allowed','new_reservations_allowed','automatic_retry_allowed')),'separate_model_free_publisher')
ctx=support.PeerControl(710,Path(__file__),P,source_files=12)
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/frozen480-execution-bindings-v1/actual707.json'


def wait_original_owner(binding):
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    source=Path(binding['original_primary']);receipt=Path(binding['owner_control'])/'owner.json'
    expected=binding['actors'][0]['expected'];api=_Windows();handle=None
    if not receipt.is_file():
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenProcess
        opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];opening.restype=ctypes.c_void_p
        handle=opening(0x1000|0x100000,False,expected['pid'])
        support.need(bool(handle),'specific_original_owner_handle_before_wait')
        support.need(api.identity(handle)['creation_filetime']==expected['creation_filetime'],'no_reused_owner_PID')
    deadline=time.monotonic()+P['maximum_wait_seconds']
    try:
        while True:
            if receipt.is_file():
                try:owner=read(receipt)
                except (OSError,ValueError):owner=None
                if owner is not None:
                    observed=closed_actor(source/'owned-job',expected,contract.OWNER_LIMITS)
                    support.need(owner==observed['result'],'original_control_and_exact_closed_Job_agree')
                    return owner
            support.need(time.monotonic()<deadline,'original_owner_wait_expired_not_retry_authority')
            if handle:support.need(api.wait(handle,0) in (0,258),'original_owner_handle_state')
            time.sleep(2)
    finally:
        if handle:api.close(handle)


def seal_quantity(primary,binding,sealer):
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
    a=binding['case'];ticket_path=D/'Reservations/MainDisk'/(primary.name+'.json')
    ticket=read(ticket_path);admission=a['central_capacity_admission']
    pool=DiskCapacity(C/'p8-frozen-evaluation705-capacity-v1')
    support.need(ticket==admission['ticket'] and record(ticket_path)==admission['ticket_record'] and
        Path(ticket['registry_directory'])==pool.directory and ticket['reserved_bytes']==8*contract.GIB,
        'same_original705_ticket_and_registry')
    arguments=dict(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',maximum_bytes=8*contract.GIB,maximum_files=50000)
    pointer_path=D/'Seals'/primary.name/'pointer.archive.json'
    with exclusive_dispatch(D/'Locks'/('frozen480-reading-'+primary.name+'.lock')):
        with redirect_stdout(io.StringIO()):
            if not pointer_path.exists():sealer.seal(SimpleNamespace(**arguments,attempt=primary,role='native',seal_id=primary.name))
            sealer.verify(SimpleNamespace(**arguments,verify_pointer=pointer_path))
        pointer=read(pointer_path)
        support.need(pointer['status']==contract.terminal(primary) and pointer['attempt_relative']=='NativeChecks/'+primary.name,
            'same_verified_whole_archive_and_terminal_status')
        with pool.transaction() as db:
            allocation=db.execute('SELECT state,actual,closure_record FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
            support.need(allocation is not None,'original_allocation_exists');state=allocation['state']
            if state=='committed':support.need(allocation['actual']==pointer['total_bytes'] and
                json.loads(allocation['closure_record'])==pointer,'same_existing_committed_pointer')
        if state=='reserved':
            pool.admit(ticket_path,case_id=contract.CASE,root_commit=ticket['root_commit'],
                storage_id=ticket['storage_id'],minimum_bytes=8*contract.GIB)
            settled=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
            support.need(settled['exceeded_reservation'] is settled['over_capacity'] is False,'original_quantity_not_exceeded')
        else:support.need(state=='committed','no_unknown_allocation_state')
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**arguments,verify_pointer=pointer_path))
    return dict(complete=True,archive=str(primary),archive_pointer=ref(pointer_path),status=pointer['status'],
        quantity_settled=True,existing_commit_reused=state=='committed',Native_replayed=False,
        new_claims_created=False,new_reservations_created=False,scientific_reading_complete=False)


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_reservations_created=False,
        new_claims_created=False,scientific_completion_attested=False)
    try:
        own,_=ctx.declaration();binding_path=C/'p8-peer708-aqua3060-01/bindings.json'
        support.need(binding_path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG),'exact_Git_binding708')
        binding=contract.bindings(binding_path);source=Path(binding['original_primary'])
        contract.frozen_context(source,binding);contract.claim_scope(source,binding)
        for stage,raw_scope in [(709,'p8-archive709'),(697,'p8-activity697')]:
            base=C/f'p8-peer{stage}-aqua3060-01'
            for name in ('verification.json','owner.json'):
                support.need((base/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                    'Docs/StructTrain/AxoneTimeLearner/Attempts/'+raw_scope+'/'+name),'exact_closed_qualification')
            support.need(support.natural(read(base/'owner.json')) and read(base/'verification.json')['complete'] is True,
                'natural_metadata_qualification')
        qualified=read(C/'p8-peer709-aqua3060-01/verification.json')
        support.need(len(qualified['actual_metadata_faults_rejected'])==12 and qualified['dispatch_tests_run']==5 and
            record(OWN/'p8_frozen480_archive.py')=={k:qualified['archive_contract'][k] for k in ('bytes','sha256')} and
            record(OWN/'p8_frozen_evaluation_archive.py')=={k:qualified['reused_capture_module'][k] for k in ('bytes','sha256')},
            'same_actual709_contract_and_capture_code')
        copied=read(C/'p8-peer697-aqua3060-01/verification.json')
        support.need(copied['actual_closed_archive_copy_verified'] is copied['publication_copy_seal_quantity_probe_path_qualified'] is True and
            record(OWN/'p8_activity_publication.py')==copied['publication_source'],'same_actual697_whole_copy_helper')
        publisher=ownership.current_owner(ctx.job,ctx.entry,P['limits'])
        save(ctx.out/'publisher-preflight.json',dict(complete=True,actual709_contract=True,actual697_copy_helper=True,
            binding=ref(binding_path),current_publisher=publisher,models_executed=False,full_closed_path_exercised=False))
        owner=wait_original_owner(binding)
        destination=D/'NativeChecks'/contract.ATTEMPT
        whole=copy_complete(source,destination)
        copy_new(Path(binding['owner_control'])/'owner.json',destination/'owner.json',record(Path(binding['owner_control'])/'owner.json'))
        save(destination/'closed-controller.json',dict(complete=True,producer_root=binding['scientific_producer_root'],
            producer_bin=binding['scientific_producer_bin'],actual_closed_owner=owner,
            case_result=ref(source/'result.json'),Native_replayed=False,scientific_reading_complete=False,
            original_primary=str(source)))
        copy_new(binding_path,destination/'execution-binding.json',record(binding_path))
        manifest=read(destination/'runtime.json');runtime=destination/'retained-runtime';runtime.mkdir(exist_ok=False)
        assets=[manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries'],*manifest['runtime_auxiliary_files'].values()]
        support.need(len(assets)==len({Path(r['path']).name.casefold() for r in assets})==20,'all20_private_runtime_assets')
        for row in assets:copy_new(row['path'],runtime/Path(row['path']).name,dict(bytes=row['size'],sha256=row['sha256']))
        mappings=read(destination/'native-gate/process/loaded-files.json') if (destination/'native-gate/process/loaded-files.json').is_file() else []
        from Scripts.StructTrain.TimeLearner.runtime import file_record
        mismatches=[]
        for row in mappings:
            try:actual=file_record(Path(row['path']))
            except Exception as error:actual=dict(error=str(error))
            if actual!=row:mismatches.append(dict(expected=row,actual=actual))
        save(destination/'origin-module-reading.json',dict(complete=True,files=mappings,
            all_origin_module_bytes_match=bool(mappings) and not mismatches,mismatches=mismatches,models_executed=False))
        context=destination/'publication-context';context.mkdir(exist_ok=False)
        for name in [r['name'] for r in own['files']]+['source.json','protocol.json','source-packet-verification.json']:
            copy_new(OWN/name,context/name,record(OWN/name))
        for name in ('request.json','owned-process.json'):
            copy_new(ctx.job/name,context/'publisher-job'/name,record(ctx.job/name))
        files,total=inventory(destination,8*contract.GIB,50000)
        publication=dict(complete=True,original_primary=str(source),case_id=contract.CASE,attempt_id=contract.ATTEMPT,
            Native_executed=False,new_claims_created=False,new_reservations_created=False,scientific_completion_attested=False,
            producer_root=own['root_commit'],producer_bin=own['bin_commit'],publisher_original_current_observation=publisher,
            files=files,total_bytes=total,whole_copy=whole)
        candidate=contract.terminal(destination,publication=publication)
        support.need(candidate['publication_record_durable'] is False,'candidate_before_durable_marker')
        save(destination/'case-publication.json',publication)
        durable=contract.terminal(destination)
        support.need(durable==dict(candidate,publication_record_durable=True),'same_terminal_after_publication')
        sealer=support.load('frozen480_publisher_sealer',OWN/'Seal-Server15Attempt.py')
        result=seal_quantity(destination,binding,sealer);save(ctx.out/'publication.json',result)
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            archive=str(destination),publication=ref(ctx.out/'publication.json'),
            quantity_settled=True,positive_closed_Native_evidence_complete=durable['positive_closed_Native_evidence_complete'])
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
