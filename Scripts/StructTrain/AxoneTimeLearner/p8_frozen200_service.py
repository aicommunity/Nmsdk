"""Frozen queue616. Preparation is read-only. Publication/reading require real startup."""
from pathlib import Path
import sys
import p8_single_frozen_consumer as single

D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
ADMISSION=BASE+'P8/actual-frozen-evaluation-v1/p8eval_span200_r01_same_o7_uniform_managed_seq.json'
INPUTS=[BASE+s for s in ('P8/independent-evaluation-source-v1/p8_eval_span200_r01_same_offset7.json',
                         'P8/common-input-panels-v1/p8_inputs_span200_r01_same_offset7.json',
                         'P6/main-inputs-v1/span200_f20000.json')]
CONTEXT={'verification.json':dict(bytes=3208,sha256='97166bac457b83f423651873fc130fb73c0f2297f5fe1f4c85cb9a48105bf219'),
         'owner.json':dict(bytes=832,sha256='034f7b263e1b5e8925afb2d67791623e0a038faea96dd435cab5c2d4c163c9d3')}


def prepare_reader(ctx,support):
    import p8_cohort_independent_reading as context_reader
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    own,_=ctx.declaration()
    need=support.need
    directory=support.C/'p8-reader607-context-frozen-01'
    need(all(support.record(directory/name)==rec for name,rec in CONTEXT.items()),'frozen_context607')
    proof=support.read(directory/'verification.json')
    need(proof['complete'] and proof['source_files']==19 and support.natural(support.read(directory/'owner.json')),
         'closed_context607')
    context_reader.load_reader_context(directory/'modules',proof['records'])
    evaluation=support.load('p8_scientific_evaluation_reading',ctx.own/'p8_scientific_evaluation_reading.py')
    sealer=support.load('frozen200_sealer',ctx.own/'Seal-Server15Attempt.py')
    sys.path.insert(0,str(ctx.own))
    import p8_native_evaluation_request as request
    import p8_frozen_evaluation_reading as reader
    need(callable(evaluation.read_case) and callable(sealer.seal) and callable(sealer.verify)
         and callable(reader.read_published_cases) and callable(DiskCapacity),'reader_chain')
    def raw(path):
        return ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
    admission=raw(ADMISSION)
    a=request.strict(admission)
    need(a['attempt_id']==single.ATTEMPT and a['execution_node']=='AQUA3060' and
         a['span_ms']==200 and a['Train_allowed'] is a['Cal_allowed'] is a['automatic_native_retry_allowed'] is False,
         'only_frozen_200')
    rows={r['name']:r for r in a['data_inputs']}
    need(len(rows)==len(a['data_inputs'])==5 and all(support.ref(r['path'])=={k:r[k] for k in ('path','bytes','sha256')} for r in rows.values()),'five_original_files')
    parent=a['accepted_parent_scope']
    review=D/parent['review_relative']
    need(support.record(review/'verification.json')==parent['reader_proof'] and
         support.record(review/'owner.json')==parent['reader_owner'] and
         support.natural(support.read(review/'owner.json')),'parent_closed')
    checked=support.read(review/'verification.json')
    cal=checked['calibration']
    freeze_raw=Path(rows['P8_external_freeze']['path']).read_bytes()
    freeze=request.strict(freeze_raw)
    need(checked['complete'] and checked['whole_TrainCal_semantics_read'] and cal['complete'] and
         freeze['run_id']==a['original_case_id'] and freeze['tree_sha256']==cal['tree_sha256'],'verified_parent')
    recipient,=freeze['recipients']
    prior,=cal['recipient_outcomes']
    model=cal['final_receiver_fingerprints'][recipient['receiver_id']]
    need(recipient['receiver_id']==prior['receiver_id'] and recipient['threshold']==prior['threshold']==model['threshold']
         and recipient['model_sha256']==model['model_sha256'] and recipient['calibration_state']==prior['state'],
         'same_post_cal_model')
    cache={path:raw(path) for path in INPUTS}
    need(request.panels.raw_record(cache[INPUTS[0]])==a['source_evaluation_record'],'evaluation_source')
    packet,summary=request.build_phase_packet(*(cache[path] for path in INPUTS),freeze_raw)
    need(packet==Path(rows['P8_evaluation_phase_packet']['path']).read_bytes() and
         summary['expected_windows']==a['expected_windows']==266 and
         summary['expected_fresh_imports']==a['expected_fresh_imports']==2 and
         all(support.ref(r['path'])=={k:r[k] for k in ('path','bytes','sha256')} for r in rows.values()),'original_packet')
    evidence=dict(summary=summary,admission=single.builder.record(admission),packet=single.builder.record(packet),
                  inputs={k:single.builder.record(v) for k,v in cache.items()},reader_modules=proof['source_files'],
                  frozen_tree=freeze['tree_sha256'],frozen_model=recipient['model_sha256'])
    return evidence,sealer,evaluation,cache


def execute(ctx,support,role):
    """Call once from the separately declared publisher or reader after startup."""
    need=support.need
    policy=ctx.protocol
    need(role in ('publish','read') and policy['maximum_wait_seconds']==172800 and
         policy['limits']['maximum_wall_seconds']==(180000 if role=='publish' else 216000),'original_limits')
    if role=='publish':
        result=single.publish(ctx,support)
        if result['complete']:
            one,=result['publications']
            need(one['attempt_id']==single.ATTEMPT and not result['failures'],'one_original_publication')
        return result
    evidence,sealer,evaluation,cache=prepare_reader(ctx,support)
    need(evidence['admission']==policy['selected_frozen_binding']['admission_record'],'admission_pin')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    output=D/'Reviews/p8-frozen616-span200-independent-01'
    output.mkdir(exist_ok=False)
    support.save(output/'input-proof.json',evidence)
    result=single.read(ctx,data_root=D,output=output,sealer=sealer,
                       pool=DiskCapacity(support.C/'p8-frozen-evaluation613-capacity-v1'),
                       evaluation_reader=evaluation,input_bytes=cache.__getitem__)
    if result['complete']:
        need(result['finished']==[single.ATTEMPT] and not result['pending_not_read'] and not result['failed'],
             'one_independent_read')
    return result
