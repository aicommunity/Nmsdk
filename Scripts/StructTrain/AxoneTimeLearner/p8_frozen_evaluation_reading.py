"""Read every frozen Evaluation window after closed publication and accounting.

No simulation or threshold fitting. The qualified full reader examines the
native frames, dense scalars, events, phase projections and cold replays.
"""
import json
from pathlib import Path
import time
import traceback

from p8_peer_closed_transport import read,record,save
import p8_frozen_evaluation_archive as contract
from p8_cohort_independent_reading import seal_and_account

D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
INPUT_BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'


def need(condition,reason):
    if not condition:raise ValueError('p8_frozen_reading_'+reason)


def read_case(primary,output,*,evaluation_reader,input_bytes,archive_contract=contract):
    contract=archive_contract
    import p8_native_evaluation_request as request
    primary=Path(primary).resolve(strict=True);output=Path(output).resolve(strict=True)
    need(output.is_dir() and not output.is_relative_to(primary) and not primary.is_relative_to(output),'separate_private_output')
    status=contract.terminal(primary);save(output/'closed-archive-status.json',status)
    need(status['publication_record_durable'] is status['positive_closed_Native_evidence_complete'] is True,
        'whole_closed_capture_required_no_automatic_replay')
    binding=contract.bindings(primary/'cohort-binding.json');expected=binding['cases'][primary.name]
    span=expected['span_ms'];a=expected['admission']
    evaluation_raw=input_bytes(INPUT_BASE+f'P8/independent-evaluation-source-v1/p8_eval_span{span}_r01_same_offset7.json')
    panel_raw=input_bytes(INPUT_BASE+f'P8/common-input-panels-v1/p8_inputs_span{span}_r01_same_offset7.json')
    corpus_raw=input_bytes(INPUT_BASE+f'P6/main-inputs-v1/span{span}_f20000.json')
    need(request.panels.raw_record(evaluation_raw)==a['source_evaluation_record'],'original_exact_evaluation_source')
    source=request.strict(evaluation_raw);request.evaluation.validate(source,panel_raw,corpus_raw)
    freeze_path=primary/'inputs/P8_external_freeze';freeze_raw=freeze_path.read_bytes();freeze=request.strict(freeze_raw)
    packet,summary=request.build_phase_packet(evaluation_raw,panel_raw,corpus_raw,freeze_raw)
    need(packet==(primary/'inputs/P8_evaluation_phase_packet').read_bytes() and
        summary['expected_windows']==266 and summary['expected_fresh_imports']==2,'exact_all_phase_packet_from_original_inputs')
    need(freeze['run_id']==a['original_case_id'],'original_run_id')
    scope=a['accepted_parent_scope'];review=D/scope['review_relative']
    need(record(review/'verification.json')==scope['reader_proof'] and record(review/'owner.json')==scope['reader_owner'],
        'same_independently_accepted_parent_reading')
    proof=read(review/'verification.json');cal=proof['calibration']
    need(proof['complete'] is proof['whole_TrainCal_semantics_read'] is cal['complete'] is True and
        freeze['tree_sha256']==cal['tree_sha256'],'same_verified_postcal_tree')
    old_outcomes={r['receiver_id']:r for r in cal['recipient_outcomes']}
    need(len(freeze['recipients'])==len(old_outcomes),'all_original_Cal_recipients')
    for row in freeze['recipients']:
        prior=old_outcomes[row['receiver_id']]
        model=cal['final_receiver_fingerprints'][row['receiver_id']]
        need(row['threshold']==prior['threshold']==model['threshold'] and row['model_sha256']==model['model_sha256'] and
            row['calibration_state']==prior['state'],'unchanged_frozen_model_and_Cal_including_negative')
    origin=str(Path(expected['origin_primary'])/'native-gate/native/P8ScientificEvaluationStore')
    result=evaluation_reader.read_case(primary/'native-gate/native/P8ScientificEvaluation',source,freeze,original_store_root=origin)
    need(result['complete'] is result['all_native_frames_and_dense_scalars_read'] is
        result['full_tree_receiver_thresholds_and_bindings_frozen'] is True and result['windows']==266 and
        result['models_executed'] is result['threshold_selected'] is False,'full_actual_Evaluation_not_a_prefix')
    save(output/'independent-whole-Evaluation-reading.json',result)
    need(contract.terminal(primary)==status,'whole_archive_unchanged_after_scientific_read')
    return dict(complete=True,case_id=expected['case_id'],attempt_id=primary.name,whole_Evaluation_semantics_read=True,
        windows=result['windows'],dense_scalars=result['dense_scalars'],recipients=result['recipients'],
        native_cold_imports_independently_read=True,models_executed=False,threshold_selected=False,
        full_P8_accepted=False)


def read_published_cases(*,data_root,output,binding_path,sealer,pool,evaluation_reader,input_bytes,
                         maximum_wait_seconds,poll_seconds=2.,archive_contract=contract):
    contract=archive_contract
    need(0<maximum_wait_seconds<=604800 and .25<=poll_seconds<=10,'bounded_wait')
    data_root=Path(data_root).resolve(strict=True);output=Path(output).resolve(strict=True)
    need(output.is_dir() and not output.is_relative_to(data_root/'NativeChecks'),'outputs_outside_primary_archives')
    binding=contract.bindings(binding_path);pending=dict(binding['cases']);finished=[];failed=[]
    deadline=time.monotonic()+maximum_wait_seconds
    while pending and time.monotonic()<deadline:
        for attempt,expected in list(pending.items()):
            primary=data_root/'NativeChecks'/attempt;marker=primary/'case-publication.json'
            if not marker.is_file():continue
            try:publication=read(marker)
            except json.JSONDecodeError:continue # Last-written marker may still be flushing.
            need(publication['attempt_id']==attempt and publication['case_id']==expected['case_id'],'exact_ready_case')
            directory=output/attempt;directory.mkdir(exist_ok=False)
            value=dict(complete=False,case_id=expected['case_id'],models_executed=False,full_P8_accepted=False)
            try:
                value['accounting']=seal_and_account(primary,data_root=data_root,sealer=sealer,pool=pool,archive_contract=contract)
                value['reading']=read_case(primary,directory,evaluation_reader=evaluation_reader,input_bytes=input_bytes,archive_contract=contract)
                value['complete']=True;finished.append(attempt)
            except Exception:value['error']=traceback.format_exc();failed.append(attempt)
            save(directory/'case-reader-result.json',value);del pending[attempt]
        if pending:time.sleep(min(poll_seconds,max(0.,deadline-time.monotonic())))
    result=dict(complete=not pending and not failed,finished=finished,failed=failed,pending_not_read=list(pending),
        models_executed=False,model_replays_performed=0,reading_retries_performed=0,full_P8_accepted=False)
    save(output/'frozen-reader-result.json',result);return result
