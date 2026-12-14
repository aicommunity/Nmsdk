"""Prepare immutable span480 Test inputs; qualify legacy packet compatibility."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer704-source-01'
OUT=D/'Reviews/p8-span480-phase704-preparation-01'
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('prepare704_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_saved_span480_phase_preparation' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','Train_allowed','Cal_allowed',
        'new_reservations_allowed','first_claim_consumption_allowed')),'metadata_only_scope')
ctx=support.PeerControl(704,Path(__file__),P,source_files=8)
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-span480645/'
LEGACY='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/postcal-evaluation-preparation-v1/saved-parents611.json'


def reader_execution(proof,scope):
    support.need(scope['reader_root']=='5c749eb511ed75542c4e070a4b4ef0bb9f3afdb8' and
        scope['reader_bin']=='e8983a4cfb223cefcd8dff4aced57f590f42558e' and
        proof['producer_root']==scope['reader_root'] and proof['producer_bin']==scope['reader_bin'] and
        proof['models_executed'] is proof['native_cold_import_performed'] is
        proof['threshold_selected_by_this_reader'] is proof['new_reservations_created'] is False and
        proof['whole_TrainCal_semantics_read'] is proof['quantity_settled'] is True and
        proof['training']['complete'] is proof['calibration']['complete'] is True and
        proof['independent_Test_still_required'] is True,'exact645_execution_semantics')
    return True


def worker():
    result=dict(complete=False,models_executed=False,Native_executed=False,Train_reexecuted=False,
        Cal_reexecuted=False,first_claim_consumed=False,new_reservations_created=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        scope=P['scope'];old=C/'p8-peer645-source-01'
        descriptor=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'source/source.json')
        protocol=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'source/protocol.json')
        support.need((old/'source.json').read_bytes()==descriptor and (old/'protocol.json').read_bytes()==protocol,
            'exact_Git_pinned645_descriptor_and_protocol')
        source=support.read(old/'source.json');policy=support.read(old/'protocol.json')
        support.need(source['root_commit']==scope['reader_root'] and source['bin_commit']==scope['reader_bin'] and
            policy['kind']=='axone_P8_whole_MINIPC480_TrainCal_reader645' and
            policy['Native_allowed'] is policy['new_claims_allowed'] is policy['new_reservations_allowed'] is False and
            len(source['files'])==9,'actual645_model_free_source_contract')
        for row in source['files']:
            support.need(support.record(old/row['name'])=={k:row[k] for k in ('bytes','sha256')},'all645_executed_sources')
        support.need(support.record(source['entry_record']['path'])==
            {k:source['entry_record'][k] for k in ('bytes','sha256')},'unchanged_actual645_entry')
        for name,key in [('verification.json','reader_proof'),('owner.json','reader_owner')]:
            raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name)
            support.need(support.record(D/'Reviews/p8-span480645-accepted-metadata-01'/name)==scope[key] and
                (D/'Reviews/p8-span480645-accepted-metadata-01'/name).read_bytes()==raw,'exact645_accepted_receipts')
        import p8_postcal_phase_preparation as prep
        import p8_common_input_panels as panels
        import p8_independent_evaluation as evaluation
        inputs=ctx.out/'source-inputs';inputs.mkdir(exist_ok=False)
        for span in (50,100,200,480):
            for path in (panels.CORPUS_BASE+f'span{span}_f20000.json',
                panels.PANEL_BASE+f'p8_inputs_span{span}_r01_same_offset7.json',
                evaluation.BASE+f'p8_eval_span{span}_r01_same_offset7.json'):
                target=inputs/path;target.parent.mkdir(parents=True,exist_ok=True)
                with target.open('xb') as stream:stream.write(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path))
        # Existing callers keep the original strict schema and packet bytes.
        legacy=json.loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],LEGACY))
        regression=[]
        for prior in legacy['cases']:
            packet,summary=prep.prepare(prior,D,inputs)
            support.need(packet==(D/'Reviews/p8-postcal611-preparation-01'/str(prior['span_ms'])/'evaluation-phase-packet.jsonl').read_bytes(),
                'legacy611_phase_packet_bit_equal')
            regression.append(dict(span_ms=prior['span_ms'],packet_bytes=len(packet),exact_original611_packet=True))
        proof=support.read(D/scope['review_relative']/'verification.json');faults=[]
        for key,bad in [('models_executed',True),('native_cold_import_performed',True),
            ('threshold_selected_by_this_reader',True),('producer_root','0'*40),('quantity_settled',False)]:
            changed=copy.deepcopy(proof);changed[key]=bad
            try:reader_execution(changed,scope)
            except ValueError:faults.append(key)
            else:raise ValueError('bad645_execution_contract_accepted_'+key)
        for key in ('reader_proof','reader_owner'):
            changed=copy.deepcopy(scope);changed[key]['sha256']='0'*64
            try:prep.prepare(changed,D,inputs,validate_reader_execution=reader_execution)
            except ValueError:faults.append(key)
            else:raise ValueError('bad645_receipt_hash_accepted_'+key)
        packet,summary=prep.prepare(scope,D,inputs,validate_reader_execution=reader_execution)
        support.need(summary['span_ms']==480 and summary['expected_windows']==266 and summary['expected_fresh_imports']==2,
            'complete_frozen480_Test_historical_cold_phases')
        with (OUT/'evaluation-phase-packet.jsonl').open('xb') as stream:stream.write(packet)
        summary.update(packet=support.ref(OUT/'evaluation-phase-packet.jsonl'),scope=scope,
            reader_execution_contract='actual_Git_pinned645_model_free_source_and_terminal_semantics')
        support.save(OUT/'preparation.json',summary)
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            prepared=summary,legacy_regression=regression,negative_controls_rejected=faults,
            scientific_dispatch_admitted=False,independent_Test_executed=False,full_P8_accepted=False)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
