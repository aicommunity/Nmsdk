"""Read all original707 Test windows only after closed710 publication."""
from contextlib import redirect_stdout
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
OWN=C/'p8-peer711-source-01'
PUB=C/'p8-peer710-aqua3060-01'
OUT=D/'Reviews/p8-full-frozen480-reader711-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
import p8_frozen480_archive as contract
import p8_server15_cohost_resources as actors
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_full_standalone_frozen480_reader' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed','new_tickets_allowed',
        'threshold_selection_allowed','automatic_retry_allowed')) and
    P['allowed_publication_roots']==['1b21035fa9f2c6049be556152152f9e6165830d8'],'full_reader_without_execution_authority')
ctx=support.PeerControl(711,Path(__file__),P,source_files=16)
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'


def publisher_sources(own):
    source=C/'p8-peer710-source-01'
    for name in ('source.json','protocol.json','source-packet-verification.json'):
        support.need((source/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            RAW+'p8-publisher710-startup/source/'+name),'exact_pinned_actual710_source_context')
    descriptor=support.read(source/'source.json')
    support.need(descriptor['root_commit']==P['allowed_publication_roots'][0] and len(descriptor['files'])==12,
        'one_actual710_producer')
    for row in descriptor['files']:
        support.need(support.record(source/row['name'])=={k:row[k] for k in ('bytes','sha256')},'all12_executed710_sources')
    support.need(support.record(descriptor['entry_record']['path'])==
        {k:descriptor['entry_record'][k] for k in ('bytes','sha256')},'actual_unchanged710_entry')
    for name in ('publisher-preflight.json','owned-job/request.json','owned-job/owned-process.json','owned-job/limits-before-exec.json'):
        support.need((PUB/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            RAW+'p8-publisher710-startup/'+name),'exact_initial710_role_and_Job')
    return descriptor


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_reservations_created=False,
        new_claims_created=False,threshold_selected=False,full_Evaluation_data_semantics_complete=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False);publisher=publisher_sources(own)
        import p8_interleaved_reader_context as loader
        context=C/'p8-reader646-context-frozen-01'
        support.need((context/'module-inventory.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            BASE+'P8/interleaved-reader-context-v1/context646.json'),'exact_qualified646_inventory')
        for name in ('verification.json','owner.json'):
            path=C/'p8-peer646-aqua3060-01'/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'p8-context646/'+name),
                'actual_closed646_qualification')
        qualified=support.read(C/'p8-peer646-aqua3060-01/verification.json')
        support.need(qualified['complete'] is True and qualified['tests_run']==55 and
            support.natural(support.read(C/'p8-peer646-aqua3060-01/owner.json')),'actual55_qualified_context_tests')
        records=support.read(context/'module-inventory.json')['records']
        loader.load_reader_context(context/'modules',records)
        evaluation=support.load('p8_scientific_evaluation_reading',OWN/'p8_scientific_evaluation_reading.py')
        import p8_native_evaluation_request as request
        binding_path=C/'p8-peer708-aqua3060-01/bindings.json'
        support.need(binding_path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            BASE+'P8/frozen480-execution-bindings-v1/actual707.json'),'exact_actual708_binding')
        binding=contract.bindings(binding_path)
        observed=actors.actor(PUB/'owned-job',P['publisher_identity'],P['publisher_limits'])
        support.save(ctx.out/'reader-preflight.json',dict(complete=True,models_executed=False,modules=25,
            context_inventory=support.ref(context/'module-inventory.json'),evaluation_module=support.ref(OWN/'p8_scientific_evaluation_reading.py'),
            publisher=observed,publisher_source_root=publisher['root_commit'],expected_windows=266))
        deadline=time.monotonic()+P['maximum_wait_seconds'];last=0.
        while True:
            support.need(time.monotonic()<deadline,'publisher_wait_timeout_not_model_retry_authority')
            owner_path=PUB/'owner.json'
            if owner_path.is_file():
                try:owner=transport.read(owner_path)
                except (OSError,ValueError):owner=None
                if owner is not None:
                    closed=transport.closed_actor(PUB/'owned-job',P['publisher_identity'],P['publisher_limits'])
                    transport.save(OUT/'publisher-closed-owner.json',owner)
                    support.need(owner==closed['result'] and support.natural(owner),'natural_exact710_publisher_closure')
                    support.need((PUB/'publication.json').is_file(),'closed_publisher_without_publication_no_replay_authority')
                    break
            observed=actors.actor(PUB/'owned-job',P['publisher_identity'],P['publisher_limits'])
            if time.monotonic()-last>=60:
                last=time.monotonic();raw=(json.dumps(dict(utc_unix=time.time(),publisher=observed))+'\n').encode()
                support.need(len(raw)<=32768,'bounded_reader_wait_observation')
                with (ctx.out/'progress.jsonl').open('ab') as stream:stream.write(raw)
            time.sleep(10)
        publisher_sources(own)
        published=transport.read(PUB/'publication.json');primary=D/'NativeChecks'/contract.ATTEMPT
        pointer_path=Path(published['archive_pointer']['path'])
        support.need(published['complete'] is published['quantity_settled'] is True and published['Native_replayed'] is False and
            Path(published['archive'])==primary and transport.record(pointer_path)==
            {k:published['archive_pointer'][k] for k in ('bytes','sha256')},'exact_closed_publication_and_pointer')
        support.need((primary/'publication-context/source.json').read_bytes()==
            (C/'p8-peer710-source-01/source.json').read_bytes() and
            (primary/'publication-context/protocol.json').read_bytes()==(C/'p8-peer710-source-01/protocol.json').read_bytes(),
            'same_independently_pinned_publisher_in_archive')
        sealer=support.load('frozen480_reader711_sealer',OWN/'Seal-Server15Attempt.py')
        arguments=dict(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',maximum_bytes=8*contract.GIB,maximum_files=50000)
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**arguments,verify_pointer=pointer_path))
        status=contract.terminal(primary);pointer=transport.read(pointer_path)
        support.need(status==published['status']==pointer['status'],'same_complete_terminal_and_seal_status')
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        pool=DiskCapacity(C/'p8-frozen-evaluation705-capacity-v1');ticket=binding['case']['central_capacity_admission']['ticket']
        ticket_path=D/'Reservations/MainDisk'/(contract.ATTEMPT+'.json')
        support.need(transport.read(ticket_path)==ticket and transport.record(ticket_path)==
            binding['case']['central_capacity_admission']['ticket_record'] and Path(ticket['registry_directory'])==pool.directory,
            'same_original705_ticket')
        with pool.transaction() as db:
            allocation=db.execute('SELECT state,actual,closure_record FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
            support.need(allocation is not None and allocation['state']=='committed' and allocation['actual']==pointer['total_bytes'] and
                json.loads(allocation['closure_record'])==pointer,'independent_original_quantity_readback')
        transport.save(OUT/'closed-archive-status.json',status)
        value.update(closed_archive_verified=True,quantity_independently_verified=True)
        if status['positive_closed_Native_evidence_complete']:
            a=binding['case'];scope=a['accepted_parent_scope'];review=D/scope['review_relative']
            cal_owner=D/scope['reader_owner_relative']
            support.need(transport.record(review/'verification.json')==scope['reader_proof'] and
                transport.record(cal_owner)==scope['reader_owner'] and support.natural(transport.read(cal_owner)),
                'same_exact_independently_accepted645_parent')
            proof=transport.read(review/'verification.json');cal=proof['calibration']
            support.need(proof['complete'] is proof['whole_TrainCal_semantics_read'] is cal['complete'] is True,
                'full_actual_TrainCal_parent_not_metadata_only')
            source_raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+'P8/independent-evaluation-source-v1/p8_eval_span480_r01_same_offset7.json')
            panel_raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+'P8/common-input-panels-v1/p8_inputs_span480_r01_same_offset7.json')
            corpus_raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+'P6/main-inputs-v1/span480_f20000.json')
            support.need(request.panels.raw_record(source_raw)==a['source_evaluation_record'],'same_exact_original_Test_source')
            source=request.strict(source_raw);request.evaluation.validate(source,panel_raw,corpus_raw)
            freeze_raw=(primary/'inputs/P8_external_freeze').read_bytes();freeze=request.strict(freeze_raw)
            packet,summary=request.build_phase_packet(source_raw,panel_raw,corpus_raw,freeze_raw)
            support.need(packet==(primary/'inputs/P8_evaluation_phase_packet').read_bytes() and summary['expected_windows']==266 and
                summary['expected_fresh_imports']==2 and freeze['run_id']==a['original_case_id'] and
                freeze['tree_sha256']==cal['tree_sha256'],'all_original_frozen_phases_and_tree')
            outcomes={row['receiver_id']:row for row in cal['recipient_outcomes']}
            support.need(len(freeze['recipients'])==len(outcomes),'complete_frozen_roster')
            for row in freeze['recipients']:
                model=cal['final_receiver_fingerprints'][row['receiver_id']];prior=outcomes[row['receiver_id']]
                support.need(row['threshold']==model['threshold']==prior['threshold'] and row['model_sha256']==model['model_sha256'] and
                    row['calibration_state']==prior['state'],'all_original_frozen_models_and_thresholds')
            origin=str(Path(binding['original_primary'])/'native-gate/native/P8ScientificEvaluationStore')
            reading=evaluation.read_case(primary/'native-gate/native/P8ScientificEvaluation',source,freeze,original_store_root=origin)
            support.need(reading['complete'] is reading['all_native_frames_and_dense_scalars_read'] is
                reading['full_tree_receiver_thresholds_and_bindings_frozen'] is True and reading['windows']==266 and
                reading['models_executed'] is reading['threshold_selected'] is False,'whole266_Evaluation_not_a_prefix')
            transport.save(OUT/'independent-whole-Evaluation-reading.json',reading)
            value.update(full_Evaluation_data_semantics_complete=True,windows=reading['windows'],dense_scalars=reading['dense_scalars'],
                recipients=reading['recipients'],actual_reading=transport.ref(OUT/'independent-whole-Evaluation-reading.json'),
                native_cold_imports_independently_read=True,native_XML_roundtrip_attested=False)
        else:value['closed_negative_without_numeric_acceptance']=True
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**arguments,verify_pointer=pointer_path))
        support.need(contract.terminal(primary)==status and all(transport.record(context/'modules'/name)==record for name,record in records.items()),
            'entire_archive_and_all25_reader_sources_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
