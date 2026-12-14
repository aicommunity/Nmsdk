"""Read the original closed MINIPC480 Train/Cal; never execute a model."""
import importlib.util
import io
from contextlib import redirect_stdout
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer645-source-01')
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('reader645_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_whole_MINIPC480_TrainCal_reader645' and P['node']=='AQUA3060' and
    P['actual_attempt']=='p8-traincal583-n14-span480-r01-seq-01' and
    P['Native_allowed'] is P['new_claims_allowed'] is P['new_reservations_allowed'] is False and
    P['maximum_wait_seconds']==122400 and P['limits']==dict(memory_bytes=4*1024**3,maximum_processes=16,maximum_wall_seconds=172800),
    'explicit_original480_model_free_reader')
ctx=support.PeerControl(645,Path(__file__),P,source_files=9)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
PRIMARY=D/'NativeChecks'/P['actual_attempt']
OUT=D/'Reviews/p8-whole-span480-TrainCal645-reading-01'
GIB=1024**3


def need(value,reason):support.need(value,'reader645_'+reason)


def check_closed632():
    base=D/'Reviews/p8-archive632-qualification-01/run-01'
    for name in ('verification.json','actual-claim-controls.json','owner.json'):
        need(support.record(base/name)==P['qualified632_records'][name],'original_closed632_'+name)
    tests=support.read(base/'verification.json');claim=support.read(base/'actual-claim-controls.json')
    need(tests['complete'] is True and tests['tests_run']==4 and tests['failures']==tests['errors']==0 and
        claim['complete'] is True and claim['actual_checks']==11 and support.natural(support.read(base/'owner.json')),
        'actual_passed632_controls')


def source_contexts():
    for relative,expected in P['original_sources'].items():
        base=PRIMARY/relative;source=support.read(base/'source.json')
        need(source==expected['descriptor'],'original_Git_qualified_source_descriptor')
        need(support.record(base/'protocol.json')==expected['protocol'],'original_Git_qualified_protocol')
        for row in source['files']:
            need(Path(row['name']).name==row['name'] and support.record(base/row['name'])==
                {k:row[k] for k in ('bytes','sha256')},'every_original_source_byte')


def seal_quantity(archive,sealer,common):
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
    claim=support.read(PRIMARY/'first-native-claim.json')
    central=D/'PrimaryClaims/P8PrivateTrainCal'/archive.KEY/'first-native-claim.json'
    need(support.record(central)==support.record(PRIMARY/'first-native-claim.json'),'original_permanent_claim')
    ticket=claim['capacity_admission']['ticket'];ticket_path=D/'Reservations/MainDisk'/(archive.ATTEMPT+'.json')
    need(support.read(ticket_path)==ticket and support.record(ticket_path)==claim['capacity_admission']['ticket_record'] and
        ticket['reserved_bytes']==8*GIB and ticket['attempt_id']==archive.ATTEMPT and ticket['case_id']==archive.CASE and
        ticket['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154','original582_ticket_no_new_reserve')
    pool=DiskCapacity(support.C/'bound-runtime-control-primary-capacity-v1')
    need(Path(ticket['registry_directory'])==pool.directory,'original_capacity_registry')
    args=dict(data_root=D,archive_id=ticket['storage_id'],maximum_bytes=8*GIB,maximum_files=50000)
    pointer_path=D/'Seals'/archive.ATTEMPT/'pointer.archive.json'
    with exclusive_dispatch(D/'Locks'/('whole480-reading-'+archive.ATTEMPT+'.lock')):
        with redirect_stdout(io.StringIO()):
            if not pointer_path.exists():sealer.seal(SimpleNamespace(**args,attempt=PRIMARY,role='native',seal_id=archive.ATTEMPT))
            sealer.verify(SimpleNamespace(**args,verify_pointer=pointer_path))
        pointer=support.read(pointer_path)
        need(pointer['status']==archive.terminal(PRIMARY) and pointer['attempt_relative']=='NativeChecks/'+archive.ATTEMPT,
            'same_verified_whole_archive')
        with pool.transaction() as db:
            allocation=db.execute('SELECT state,actual,closure_record FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
            state=common.validate_allocation(allocation,pointer)
        if state=='reserved':
            pool.admit(ticket_path,case_id=archive.CASE,root_commit=ticket['root_commit'],storage_id=ticket['storage_id'],minimum_bytes=8*GIB)
            result=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
            need(result['exceeded_reservation'] is result['over_capacity'] is False,'inside_original_quantity')
    value=dict(complete=True,pointer=support.ref(pointer_path),quantity_settled=True,
        existing_commit_reused=state=='committed',new_reservations_created=False)
    support.save(OUT/'quantity-settlement.json',value)
    return pointer_path,args


def worker():
    value=dict(complete=False,finished=False,models_executed=False,new_reservations_created=False,
        quantity_settled=False,whole_TrainCal_semantics_read=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();check_closed632()
        repair=support.C/'p8-peer644-aqua3060-01'
        proof=support.read(repair/'verification.json')
        need(proof['complete'] is True and proof['Native_stopped'] is proof['claims_changed'] is proof['allocations_changed'] is False and
            proof['producer_root']=='a0d27ba32dadd74a594a51e83f184f2af4e67685' and
            support.natural(support.read(repair/'owner.json')) and
            support.record(repair/'reader633-retirement.json')==dict(bytes=2467,sha256='5ce2486221a6eb1232506b70ec12a92d0a0a6aa5d38d5d5bb11abf4c81815b98'),
            'actual_closed644_idle_only_repair')
        retired=support.read(repair/'reader633-retirement.json')
        need(retired['pid']==13072 and retired['identity']['creation_filetime']=='134414873871406129' and
            retired['controlled_exit_code']==9002 and retired['no_worker_children_verified'] is True,
            'exact_old633_retired_without_scientific_work')
        import p8_cohort_independent_reading as common
        import p8_minipc_traincal480_archive as archive
        context=support.C/'p8-reader607-context-frozen-01'
        need(support.record(context/'verification.json')==P['context_proof'] and
            support.record(context/'owner.json')==P['context_owner'],'qualified_frozen_context607_bytes')
        proof=support.read(context/'verification.json')
        need(proof['complete'] is True and proof['source_files']==19 and support.natural(support.read(context/'owner.json')),
            'actual_closed_context607')
        parent=common.load_reader_context(context/'modules',proof['records'])
        sys.path.insert(0,str(OWN))
        sealer=support.load('reader645_sealer',OWN/'Seal-Server15Attempt.py')
        OUT.mkdir(exist_ok=False)
        support.save(OUT/'waiting-for-existing-publication.json',dict(complete=False,
            path=str(PRIMARY/'publication590/closed-publication.json'),maximum_wait_seconds=P['maximum_wait_seconds'],
            Native_replayed=False,timeout_is_not_retry_authority=True))
        deadline=time.monotonic()+P['maximum_wait_seconds']
        while not (PRIMARY/'publication590/closed-publication.json').is_file():
            need(time.monotonic()<deadline,'publication_wait_exhausted_no_retry_authority');time.sleep(2)
        status=archive.terminal(PRIMARY);source_contexts()
        support.save(OUT/'actual-closed-archive-status.json',status)
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,runtime_content_identity,digest_json
        manifest=support.read(PRIMARY/'runtime.json');before=source_closure(support.SDK)
        need(before==manifest['source_closure'] and runtime_content_identity(manifest)==manifest['runtime_identity'] and
            digest_json(manifest['runtime_identity'])==archive.FP,'unchanged_qualified_runtime_and_SDK')
        pointer,args=seal_quantity(archive,sealer,common);value['quantity_settled']=True
        need(status['positive_closed_Native_evidence_complete'] is True,'closed_negative_preserved_not_scientifically_accepted')
        from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
        gate=support.read(PRIMARY/'native-gate/result.json')
        need(audit_junit(PRIMARY/'native-gate/native.xml',[archive.ID],full_names=True)==gate['inventory'],'actual_one_scientific_JUnit_body')
        process=PRIMARY/'native-gate/process';identity=support.read(process/'owned-process.json')
        ready=dict(kind='native_runtime_capture_ready',schema_version=2,pid=identity['pid'],creation_filetime=identity['creation_filetime'])
        need(support.read(process/'capture-ready.json')==ready and support.read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),
            'actual_retained_capture_handshake')
        mappings=support.read(process/'loaded-files.json');boundary=support.read(process/'boundary-loaded-files.json')
        need(support.read(process/'partial-loaded-files.json')==mappings and all(row in mappings for row in boundary) and
            len(mappings)==support.read(process/'result.json')['observed_module_files'],'actual_origin_mapping_set')
        inputs=support.read(PRIMARY/'native-gate/data-inputs-before.json')
        need(inputs==support.read(PRIMARY/'native-gate/data-inputs-after.json') and
            inputs['source_bytes_unchanged'] is inputs['staged_bytes_unchanged'] is True,'original_and_staged_inputs_unchanged')
        condition=support.read(PRIMARY/'inputs/runtime-case.json')
        origin=r'C:\Projects\nmsdk-axone-control\p8-peer589-minipc-01\native-gate\native\P8ScientificCalStore'
        reading=parent.read_parent(PRIMARY/'native-gate/native/P8ScientificTrainCal',condition,OUT,original_store_root=origin)
        need(reading['whole_TrainCal_data_semantics_read'] is True,'whole_actual_TrainCal_read')
        support.save(OUT/'independent-whole-TrainCal-reading.json',reading)
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**args,verify_pointer=pointer))
        need(source_closure(support.SDK)==before and archive.terminal(PRIMARY)==status,'whole_archive_and_SDK_unchanged_after_read')
        need(sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=256*1024**2,'bounded_scientific_reading_output')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],whole_TrainCal_semantics_read=True,
            training=reading['training'],calibration=reading['calibration'],Cal_dense_scalars=reading['Cal_dense_scalars'],
            actual_reading=support.ref(OUT/'independent-whole-TrainCal-reading.json'),pointer=support.ref(pointer),
            independent_Test_still_required=True,threshold_selected_by_this_reader=False,native_cold_import_performed=False)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())