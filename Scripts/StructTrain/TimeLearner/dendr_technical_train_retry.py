"""One explicitly authorized technical Train repeat; no automatic recovery."""
import hashlib
from pathlib import Path
from .native_evidence import load,require
from .external_archive import resolve
from .generated_metadata import write_json_record

def binding(q, original, audit, authorization):
    a=authorization
    require(a['kind']=='dendr_timelearner2_technical_Train_repeat_authorization' and a['schema_version']==1 and
        type(a['slot']) is int and 1<=a['slot']<=8 and a['global_limit']==8 and
        a['maximum_additional_scientific_Trains']==1,'technical_Train_retry_authorization_scope')
    require(q['technical_repeat'] is q['technical_retry'] is True and q['resource_pilot'] is False and
        q['kind']==original['kind']=='dendr_timelearner2_condition_Train' and q['schema_version']==4 and
        q['condition_id']==original['condition_id']==a['condition_id'] and
        q['job_id']==a['replacement_job'] and original['job_id']==a['previous_job'] and
        q['job_id']!=original['job_id'],'technical_Train_retry_identity')
    require(audit['execution']=='completed' and audit['validity']=='valid' and audit['native_model_calls']==0 and
        audit['original_job']==original['job_id'] and audit['original_request_sha256']==a['original_request_sha256'] and
        audit['complete_scientific_result_recoverable_without_Train'] is False and
        audit['original_process']['execution']=='process_error' and audit['original_process']['all_processes_closed'] is True and
        audit['source_files_unchanged'] is True and audit['source_files_deleted']==0 and
        audit['publication']['packing']['verification']['all_original_bytes_verified'] is True and
        audit['publication']['restoration']['source_archive_modified'] is False,'technical_Train_retry_requires_unrecoverable_closed_failure')
    require(q['conditional_frequency_control'] is original['conditional_frequency_control'] is False,
        'technical_Train_retry_not_frequency_promotion')
    for name in ('condition.json','corpus.json','kernel.json','receiver-archive.json'):
        require(q['files'][name]==original['files'][name],'technical_Train_retry_physical_input_changed')
    return a

def validate(controls,q,context):
    root=context.checked();controls=Path(controls)
    authorization=load(resolve(q['technical_repeat_authorization'],context))
    raw=(controls/'retry-original-request.json').read_bytes()
    require(hashlib.sha256(raw).hexdigest()==authorization['original_request_sha256'],
        'technical_Train_retry_original_request_changed')
    original=load(controls/'retry-original-request.json')
    audit=load(resolve(authorization['recovery_audit'],context))
    binding(q,original,audit,authorization)
    intent=load(root/'runs/study-control/scientific-intents'/
        (q['condition_id']+'-f'+str(authorization['frequency_hz'])+'.json'))
    require(intent['job_id']==original['job_id'],'technical_Train_retry_original_intent_changed')
    require(hashlib.sha256((controls/'contained_process.py').read_bytes()).hexdigest()==
        authorization['corrected_contained_process_sha256'],'technical_Train_retry_corrected_observer_missing')
    return authorization

def consume(controls,q,context):
    a=validate(controls,q,context);root=context.checked();folder=root/'runs/study-control/technical-repeats'
    actual=sorted(int(p.stem) for p in folder.glob('*.json'))
    require(actual==list(range(1,a['slot'])) and a['prior_consumed_slots']==actual,
        'technical_Train_retry_global_budget_changed')
    record=dict(a,reference=q['technical_repeat_authorization'])
    # Exclusive publication is the global reservation. An existing slot is
    # never reused, even if a subsequent model/preview fails.
    write_json_record(folder/(str(a['slot']).zfill(3)+'.json'),record,output_root=folder)
    return record
