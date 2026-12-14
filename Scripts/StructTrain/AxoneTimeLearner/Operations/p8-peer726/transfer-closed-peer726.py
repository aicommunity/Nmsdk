"""Wait for original722/723; retain complete closed archives on central15E."""
import json
from pathlib import Path
import shutil
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
OWN=C/'p8-peer726-source-01'
SHARED=Path(r'Y:\Nmsdk-AxoneTimeLearner-Data')
LOCAL=Path(r'D:\Nmsdk-AxoneTimeLearner-Activity691\ClosedPublication726')
CONTROL=SHARED/'Controls/p8-activity50-peer726-01'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'
BIND='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/activity-execution-bindings-v1/actual722723.json'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_activity_case_archive as base
import p8_activity_peer_archive as contract
import p8_activity_publication as publication
import p8_peer_closed_transport as transport
import p8_server15_cohost_resources as actors
P=support.read(OWN/'protocol.json');contract.validate_profile(P)
support.need(P['kind']=='axone_P8_MINIPC_activity_closed_transfer' and P['node']=='MINIPC' and
    P['maximum_wait_seconds']==129600 and P['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,
        maximum_wall_seconds=133200),'specific_bounded_whole_transfer_no_execution')
ctx=support.PeerControl(726,Path(__file__),P,source_files=9)


def worker():
    result=dict(complete=False,Native_executed=False,models_executed=False,new_claims_created=False,
        new_reservations_created=False,scientific_reading_complete=False,full_P8_accepted=False,cases={})
    try:
        own,_=ctx.declaration()
        support.need(support.record(SHARED/'archive.root.json')==P['archive_marker_record'],'identified_central_archive')
        for number,folder in ((724,C/'p8-peer724-minipc-01'),(725,SHARED/'Reviews/p8-peer725-qualified-01')):
            for name in ('verification.json','owner.json'):
                support.need((folder/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                    RAW+'p8-peer'+str(number)+'-qualified/'+name),'exact_closed_prerequisite_'+str(number))
            proof=support.read(folder/'verification.json')
            support.need(proof['complete'] is True and support.natural(support.read(folder/'owner.json')) and
                proof['peer_archive_source_record']==support.record(OWN/'p8_activity_peer_archive.py') and
                proof['base_archive_source_record']==support.record(OWN/'p8_activity_case_archive.py'),
                'same_exact_closed_consumer_sources')
            if number==724:support.need(proof['public_peer_immutable_scope_qualified'] is True,'actual_scope_qualified')
            else:support.need(proof['actual_AQUA_closed_archive_regression_unchanged'] is True,'old_AQUA_unchanged')
        binding_path=OWN/'qualified-activity-binding.json'
        with binding_path.open('xb') as stream:stream.write(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BIND))
        binding=contract.bindings(binding_path)
        support.need(support.record(binding_path)==support.record(C/'p8-peer724-minipc-01/bindings.json'),
            'same_actual_kernel_execution_binding')
        support.need(shutil.disk_usage(Path('D:/')).free>=(64+16)*1024**3 and
            shutil.disk_usage(SHARED).free>=64*1024**3,'local_staging_and_central_headroom')
        LOCAL.mkdir(parents=True,exist_ok=False);CONTROL.mkdir(parents=True,exist_ok=False)
        context=ctx.out/'transfer-source-context';context.mkdir(exist_ok=False)
        for name in ('source.json','protocol.json','source-packet-verification.json',*[r['name'] for r in own['files']]):
            shutil.copyfile(OWN/name,context/name)
        observations=[]
        for expected in binding['cases']:
            primary=Path(expected['origin_primary'])
            base.immutable_scope(primary,expected,execution_node='MINIPC')
            observations.append(dict(attempt_id=expected['attempt_id'],owner=actors.actor(primary/'owned-job',
                base.actor(expected['owner_identity']),base.OWNER)))
        support.save(ctx.out/'transfer-preflight.json',dict(complete=True,producer_root=own['root_commit'],
            producer_bin=own['bin_commit'],binding=support.ref(binding_path),specific_owners=observations,
            publication_source=support.record(OWN/'p8_activity_publication.py'),Native_executed=False))
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        for expected in binding['cases']:
            primary=Path(expected['origin_primary']);attempt=expected['attempt_id']
            wait=transport.wait_owner(primary,base.actor(expected['owner_identity']),P['maximum_wait_seconds'])
            support.save(ctx.out/('wait-'+attempt+'.json'),wait)
            transport.closed_actor(primary/'owned-job',base.actor(expected['owner_identity']),base.OWNER)
            transport.closed_actor(primary/'native-gate/process',base.actor(expected['native_identity']),base.NATIVE)
            contract.immutable_scope(primary,expected)
            support.need(shutil.disk_usage(Path('D:/')).free>=72*1024**3 and
                shutil.disk_usage(SHARED).free>=64*1024**3,'headroom_before_whole_copy')
            staged=LOCAL/attempt;copied=publication.copy_complete(primary,staged)
            transport.copy_new(binding_path,staged/'activity-binding.json',support.record(binding_path))
            runtime=support.read(staged/'runtime.json');verify_runtime(runtime)
            retained=staged/'retained-runtime';retained.mkdir(exist_ok=False)
            assets=[runtime['executable'],runtime['app_ini'],*runtime['resolved_libraries'],*runtime['runtime_auxiliary_files'].values()]
            support.need(len(assets)==len({Path(r['path']).name.casefold() for r in assets})==20,'all20_distinct_assets')
            for asset in assets:
                transport.copy_new(asset['path'],retained/Path(asset['path']).name,
                    dict(bytes=asset['size'],sha256=asset['sha256']))
            # The consumer context is retained separately from the original
            # execution-context; no original source/receipt is rewritten.
            publication.copy_complete(context,staged/'peer-transfer-context')
            status=contract.terminal(staged)
            destination=SHARED/'NativeChecks'/attempt
            uploaded=publication.copy_complete(staged,destination)
            support.need(contract.terminal(destination)==status,'same_terminal_status_after_full_peer_transfer')
            value=dict(complete=True,attempt_id=attempt,case_id=expected['case_id'],origin_primary=str(primary),
                archive=str(Path(r'E:\Nmsdk-AxoneTimeLearner-Data')/'NativeChecks'/attempt),
                source_copy=copied,central_copy=uploaded,status=status,all20_runtime_assets_retained=True,
                Native_replayed=False,new_claims_created=False,new_reservations_created=False,
                central_seal_quantity_and_independent_reading_still_required=True)
            result['cases'][attempt]=value
            support.save(CONTROL/(attempt+'-transferred.json'),value)
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            all_original_jobs_closed=True,Native_replayed=False)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':
    if sys.argv[1:]==['--worker']:raise SystemExit(worker())
    code=ctx.run()
    # This runs only after the actual nested Job has closed and its original
    # owner receipt exists. A timeout does not confer any replay authority.
    if CONTROL.is_dir():
        copied=publication.copy_complete(ctx.out,CONTROL/'closed-controller')
        support.save(CONTROL/'publisher-closed.json',dict(complete=True,controller_copy=copied,
            owner=support.read(ctx.out/'owner.json'),verification=support.read(ctx.out/'verification.json'),
            Native_executed=False,new_claims_created=False,new_reservations_created=False))
    raise SystemExit(code)
