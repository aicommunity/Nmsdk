"""Publish each closed681 case in place on15E, seal and settle its existing ticket."""
from contextlib import redirect_stdout
import importlib.util
import io
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer683-source-01';SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
spec=importlib.util.spec_from_file_location('publish683_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json');GIB=1024**3
support.need(P['kind']=='axone_P8_rewired681_closed_publication683' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['new_claims_allowed'] is P['new_reservations_allowed'] is False and P['maximum_wait_seconds']==199800 and
    P['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=205200),'finite683_two_closed_cases_only')
ctx=support.PeerControl(683,Path(__file__),P,source_files=8)
ARCHIVE_ID='7d37d9df-beda-4bdd-9cc2-7068e364f154'
BINDING=C/'p8-peer682-aqua3060-01/bindings.json'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-binding682/'


def publish(expected,node,contract,transport,sealer):
    primary=Path(expected['origin_primary']);attempt=expected['attempt_id'];destination=D/'NativeChecks'/attempt
    support.need(not destination.exists(),'new_closed_archive_destination')
    owner=transport.closed_actor(primary/'owned-job',contract.actor_expected(expected['owner_identity']),contract.OWNER_LIMITS)
    native=transport.closed_actor(primary/'native-gate/process',contract.actor_expected(expected['native_identity']),contract.NATIVE_LIMITS)
    controller=support.read(primary/'closed-controller.json')
    support.need(controller['complete'] is True and controller['actual_closed_owner']==owner['result'],'original_complete_controller_closure')
    before,total=transport.inventory(primary,6*GIB,50000);destination.mkdir()
    for name,row in before.items():transport.copy_new(primary/name,destination/name,row)
    # The complete case source context was copied by the original681 parent
    # before its closed-controller marker. Never reconstruct that context here.
    support.need((destination/'execution-context/source.json').is_file(),'actual_original_closed_execution_context')
    transport.copy_new(BINDING,destination/'execution-binding.json',contract.BINDING_RECORD)
    cohort=destination/'cohort-evidence';cohort.mkdir()
    for name,row in node['parent_files'].items():transport.copy_new(Path(node['parent_origin'])/name,cohort/name,row)
    manifest=support.read(primary/'runtime.json');runtime=destination/'retained-runtime';runtime.mkdir()
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    verify_runtime(manifest)
    for row in [manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries'],*manifest['runtime_auxiliary_files'].values()]:
        transport.copy_new(row['path'],runtime/Path(row['path']).name,dict(bytes=row['size'],sha256=row['sha256']))
    after,after_total=transport.inventory(primary,6*GIB,50000)
    support.need(after==before and after_total==total and all(transport.record(destination/name)==row for name,row in before.items()),'whole_original_and_copied_inventory_exact')
    publication=ctx.out/expected['label'];publication.mkdir()
    support.save(publication/'original-inventory.json',before)
    status=contract.terminal(destination)
    capture=native['result'].get('runtime_provenance')=='loaded_files_captured'
    if capture:
        mappings=transport.read(primary/'native-gate/process/loaded-files.json')
        support.need(all(file_record(Path(row['path']))==row for row in mappings),'actual_closed_loaded_module_bytes')
    arguments=dict(data_root=D,archive_id=ARCHIVE_ID,maximum_bytes=8*GIB,maximum_files=50000)
    pointer=D/'Seals'/attempt/'pointer.archive.json'
    with redirect_stdout(io.StringIO()):
        sealer.seal(SimpleNamespace(**arguments,attempt=destination,role='native',seal_id=attempt))
        sealer.verify(SimpleNamespace(**arguments,verify_pointer=pointer))
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1');a=expected['admission'];ticket=Path(a['capacity_ticket']['path'])
    support.need(transport.record(ticket)=={k:a['capacity_ticket'][k] for k in ('bytes','sha256')},'same_original679_ticket')
    ticket_value=transport.read(ticket);support.need(ticket_value==a['central_capacity_admission']['ticket'],'exact_original679_ticket_content')
    sealed=transport.read(pointer);settlement=pool.commit_closed(ticket_value['token'],sealed['total_bytes'],sealed)
    support.need(settlement['exceeded_reservation'] is settlement['over_capacity'] is False,'closed_archive_inside_original_grant')
    result=dict(complete=True,case_id=expected['case_id'],attempt_id=attempt,original_primary=str(primary),archive=str(destination),
        original_files=len(before),original_bytes=total,archive_pointer=transport.ref(pointer),status=status,quantity_settlement=settlement,
        Native_replayed=False,new_claims_created=False,scientific_reading_complete=False,full_P8_accepted=False)
    support.save(publication/'publication.json',result)
    return result


def worker():
    value=dict(complete=False,Native_executed=False,new_claims_created=False,new_reservations_created=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();sys.path.insert(0,str(SDK));sys.path.insert(0,str(OWN))
        for name in ('verification.json','owner.json','bindings.json'):
            path=C/'p8-peer682-aqua3060-01'/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),'exact_closed682_actual_binding')
        support.need(support.natural(support.read(C/'p8-peer682-aqua3060-01/owner.json')) and
            support.read(C/'p8-peer682-aqua3060-01/verification.json')['complete'] is True,'positive_closed682_binding')
        contract=support.load('publish683_contract',OWN/'p8_rewired_case_archive.py')
        transport=support.load('publish683_transport',OWN/'p8_peer_closed_transport.py')
        actors=support.load('publish683_actors',OWN/'p8_server15_cohost_resources.py')
        sealer=support.load('publish683_sealer',OWN/'Seal-Server15Attempt.py')
        node=contract.bindings(BINDING);faults=[]
        for expected in node['cases']:
            primary=Path(expected['origin_primary']);contract.immutable_scope(primary,expected,node)
            original_read=contract.read
            edits=[('wrong_root','first-native-claim.json',lambda d:d.update(producer_root='0'*40)),
                ('wrong_key','first-native-claim.json',lambda d:d.update(physical_execution_sha256='0'*64)),
                ('wrong_test','gate-specification.json',lambda d:d.update(expected_test_ids=['Wrong.Test'])),
                ('wrong_budget','gate-specification.json',lambda d:d.update(process_limits=dict(memory_bytes=5*GIB,maximum_processes=16))),
                ('wrong_runtime','runtime.json',lambda d:d.update(runtime_fingerprint='0'*64)),
                ('wrong_launch','case-launch.json',lambda d:d.update(source_bin='0'*40))]
            for name,relative,change in edits:
                def faulty(path,relative=relative,change=change):
                    document=original_read(path)
                    if Path(path)==primary/relative:change(document)
                    return document
                contract.read=faulty
                try:
                    try:contract.immutable_scope(primary,expected,node)
                    except ValueError:faults.append(expected['label']+':'+name)
                    else:raise RuntimeError('invalid archive scope accepted')
                finally:contract.read=original_read
        support.need(len(faults)==12,'twelve_real_metadata_archive_fault_controls')
        support.save(ctx.out/'controls.json',dict(complete=True,faults_rejected=faults,actual_case_files_modified=False))
        deadline=time.monotonic()+199800;published={};last=0.
        while len(published)<2:
            support.need(time.monotonic()<deadline,'publication_wait_exhausted_no_replay_authority')
            observations=[]
            for expected in node['cases']:
                label=expected['label']
                if label in published:continue
                primary=Path(expected['origin_primary'])
                if (primary/'owner.json').is_file() and (primary/'closed-controller.json').is_file():
                    published[label]=publish(expected,node,contract,transport,sealer);continue
                observations.append(dict(label=label,owner=actors.actor(primary/'owned-job',contract.actor_expected(expected['owner_identity']),contract.OWNER_LIMITS)))
            if time.monotonic()-last>=60:
                last=time.monotonic();row=dict(observed_utc_unix=time.time(),published=list(published),specific_actors=observations,
                    model_execution_performed=False,missing_observation_does_not_authorize_replay=True)
                raw=(__import__('json').dumps(row,allow_nan=False)+'\n').encode();support.need(len(raw)<=32768,'bounded_publication_heartbeat')
                with (ctx.out/'progress.jsonl').open('ab') as stream:stream.write(raw)
            if len(published)<2:time.sleep(10)
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],cases=published,
            controls_rejected=12,all_original_jobs_closed=True,scientific_reading_complete=False)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())