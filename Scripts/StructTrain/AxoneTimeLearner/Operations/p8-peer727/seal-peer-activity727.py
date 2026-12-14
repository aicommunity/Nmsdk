"""Central independent closure/whole archive/seal/original691 quantity review."""
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer727-source-01'
TRANSFER=D/'Controls/p8-activity50-peer726-01'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'
BIND='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/activity-execution-bindings-v1/actual722723.json'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_activity_case_archive as base
import p8_activity_peer_archive as contract
import p8_activity_publication as publication
import p8_peer_closed_transport as transport
P=support.read(OWN/'protocol.json');contract.validate_profile(P)
support.need(P['kind']=='axone_P8_MINIPC_activity_central_publication' and P['node']=='AQUA3060' and
    P['maximum_wait_seconds']==136800,'bounded_central_review_not_model_execution')
ctx=support.PeerControl(727,Path(__file__),P,source_files=10)


def worker():
    result=dict(complete=False,Native_executed=False,models_executed=False,new_claims_created=False,
        new_reservations_created=False,scientific_reading_complete=False,full_P8_accepted=False,cases={})
    try:
        own,_=ctx.declaration()
        def raw(path):return ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
        for number in (724,725):
            folder=D/'Reviews'/('p8-peer724-qualified-metadata-01' if number==724 else 'p8-peer725-qualified-01')
            for name in ('verification.json','owner.json'):
                support.need((folder/name).read_bytes()==raw(RAW+'p8-peer'+str(number)+'-qualified/'+name),
                    'exact_actual_closed_prerequisite')
            proof=support.read(folder/'verification.json')
            support.need(proof['complete'] is True and support.natural(support.read(folder/'owner.json')) and
                proof['peer_archive_source_record']==support.record(OWN/'p8_activity_peer_archive.py') and
                proof['base_archive_source_record']==support.record(OWN/'p8_activity_case_archive.py'),
                'qualified_exact_peer_consumer_sources')
        binding_path=OWN/'qualified-activity-binding.json'
        with binding_path.open('xb') as stream:stream.write(raw(BIND))
        binding=contract.bindings(binding_path)
        producer=json.loads(raw(RAW+'p8-transfer726-startup/source.json'))
        support.need(producer['root_commit']==P['transfer_source_root'] and
            producer['bin_commit']==P['transfer_source_bin'] and len(producer['files'])==9,'pinned_actual_peer_transfer_source')
        original_pack=C/'p8-transfer726-original-source-packet-01/root.pack'
        declared=next(r for r in producer['packs'] if r['repository_path']=='')
        support.need(support.record(original_pack)=={k:declared[k] for k in ('bytes','sha256')} and
            declared['bytes']<=1024**2,'exact_finite_original_transfer_source_pack')
        with original_pack.open('rb') as stream:ctx.command('-C',str(ctx.receiver),'index-pack','--stdin',stdin=stream)
        for row in producer['files']:
            original=ctx.blob(ctx.receiver,producer['root_commit'],row['workspace_path'])
            support.need(dict(bytes=len(original),sha256=hashlib.sha256(original).hexdigest())==
                {k:row[k] for k in ('bytes','sha256')},'all9_original_transfer_Git_sources')
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        pool=DiskCapacity(C/'p8-activity691-capacity-v1')
        for expected in binding['cases']:
            a=expected['admission']
            active=pool.admit(a['capacity_ticket']['path'],case_id=a['case_id'],
                root_commit=a['central_capacity_admission']['ticket']['root_commit'],
                storage_id=pool.capability['storage_id'],minimum_bytes=8*1024**3)
            support.need(all(active[k]==a['central_capacity_admission'][k] for k in ('ticket','ticket_record')),
                'same_original_reserved691_ticket')
        support.save(ctx.out/'publisher-preflight.json',dict(complete=True,Native_executed=False,
            source_root=own['root_commit'],source_bin=own['bin_commit'],cases=2,
            binding=support.ref(binding_path),specific_peer_transfer_identity=P['transfer_identity'],
            remote_process_live_state_attested_by_this_preflight=False,
            whole_peer_closure_and_archives_still_required=True))
        deadline=time.monotonic()+P['maximum_wait_seconds'];receipt=TRANSFER/'publisher-closed.json'
        while True:
            support.need(time.monotonic()<deadline,'specific_peer_closure_timeout_no_retry_authority')
            if receipt.is_file():
                try:closed=transport.read(receipt)
                except (OSError,json.JSONDecodeError):pass
                else:break
            time.sleep(10)
        controller=TRANSFER/'closed-controller'
        verified=transport.closed_actor(controller/'owned-job',P['transfer_identity'],P['transfer_limits'])
        support.need(verified['natural_success'] is True and support.read(controller/'owner.json')==verified['result']==closed['owner'] and
            closed['complete'] is True and closed['verification']==support.read(controller/'verification.json') and
            closed['verification']['complete'] is True,'actual_natural_whole_transfer_job_closure')
        for name in ('request.json','owned-process.json','limits-before-exec.json'):
            support.need((controller/'owned-job'/name).read_bytes()==raw(RAW+'p8-transfer726-startup/owned-job/'+name),
                'exact_original_transfer_startup_receipts')
        files,total=transport.inventory(controller,8*1024**3,50000)
        support.need(len(files)==closed['controller_copy']['files'] and total==closed['controller_copy']['total_bytes'],
            'complete_closed_transfer_controller_copy')
        context=controller/'transfer-source-context'
        support.need(support.read(context/'source.json')==producer and
            (context/'protocol.json').read_bytes()==raw(RAW+'p8-transfer726-startup/protocol.json'),
            'actual_executed_transfer_source_and_policy')
        for row in producer['files']:
            support.need(support.record(context/row['name'])=={k:row[k] for k in ('bytes','sha256')} and
                (context/row['name']).read_bytes()==ctx.blob(ctx.receiver,producer['root_commit'],row['workspace_path']),
                'all_executed_transfer_source_bytes_preserved')
        sealer=support.load('peer727_sealer',OWN/'Seal-Server15Attempt.py')
        for expected in binding['cases']:
            attempt=expected['attempt_id'];primary=D/'NativeChecks'/attempt
            transferred=transport.read(TRANSFER/(attempt+'-transferred.json'))
            support.need(transferred==closed['verification']['cases'][attempt] and transferred['complete'] is True and
                transferred['Native_replayed'] is False and Path(transferred['archive'])==primary,'specific_complete_case_transfer')
            files,total=transport.inventory(primary,8*1024**3,50000)
            support.need(len(files)==transferred['central_copy']['files'] and total==transferred['central_copy']['total_bytes'],
                'whole_uploaded_case_inventory')
            a=expected['admission']
            support.need((primary/'first-native-claim.json').read_bytes()==Path(a['first_claim']).read_bytes(),
                'unchanged_single_central_physical_claim')
            support.need(contract.terminal(primary)==transferred['status'],'independent_central_terminal_and_capture_review')
            value=publication.seal_and_settle(primary,data_root=D,sealer=sealer,contract=contract,pool=pool)
            folder=ctx.out/attempt;folder.mkdir(exist_ok=False)
            support.save(folder/'publication.json',value);result['cases'][attempt]=value
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            all_original_jobs_closed=True,original691_quantities_settled=True,Native_replayed=False)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
