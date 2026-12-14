"""Closed technical outcomes release an executor, never attest classification."""
import re
import peer_main_evaluation as p

KIND='axone_peer_main_technical_group_closure'
SCIENCE='2d04f864c50668c291dc60a165a0fe94d2f7835a'


def need(value,reason):p.need(value,'technical_closure_'+reason)


def reference(value):
    return (type(value)is dict and set(value)=={'path','bytes','sha256'}and
        type(value['path'])is str and bool(value['path'])and type(value['bytes'])is int and value['bytes']>0 and
        type(value['sha256'])is str and re.fullmatch('[0-9a-f]{64}',value['sha256'])is not None)


def closed(job):
    # A nonzero result or controlled termination stays a technical failure.
    # Closure does not require successful execution, but does require actual exit.
    times=job.get('process_times')if type(job)is dict else None
    valid_times=(type(times)is dict and all(type(times.get(k))is str and times[k].isdigit()
        for k in ('creation_filetime','exit_filetime'))and
        int(times['exit_filetime'])>=int(times['creation_filetime'])>0)
    # Backend verification can fail after it has already captured exit times
    # and closed the Job. Its invalid result is preserved, not made natural.
    return (valid_times and type(job)is dict and job.get('validity')in ('valid','provenance_missing','invalid_or_incomplete')and job.get('all_processes_closed')is True and
        type(job.get('returncode'))is int and type(job.get('descendants_terminated'))is bool and
        job.get('execution')in ('completed','process_error','timeout','cancelled','descendants_remaining'))


def natural(job):
    return closed(job)and job['validity']=='valid'and job['execution']=='completed'and job['returncode']==0 and job['descendants_terminated']is False


def validate(value,plan,group,node):
    need(type(group)is int and 1<=group<=25 and node in ('AQUA3060','MINIPC','RYZEN7-5825U'),'identity')
    need(type(value)is dict and value.get('kind')==KIND and type(value.get('schema_version'))is int and value['schema_version']==1,
        'schema')
    need(value.get('compiled_root_commit')==p.ROOT and value.get('scientific_producer_root')==SCIENCE and
        type(value.get('group_ordinal'))is int and value['group_ordinal']==group and value.get('execution_node')==node,
        'original_group')
    for key in ('finished','complete','execution_accounted','all_owned_native_jobs_closed','all_finalizer_reader_jobs_closed'):
        need(value.get(key)is True,'incomplete_'+key)
    for key in ('models_executed','training_repeated','native_retried','original_g00_repeated',
                'native_checks_attested','full_numeric_reading_attested','classification_attested','scientific_matrix_complete'):
        need(value.get(key)is False,'promotion_'+key)
    need(re.fullmatch('[0-9a-f]{40}',value.get('metadata_producer_root',''))is not None,'producer')
    evidence=value.get('evidence')
    need(type(evidence)is dict and set(evidence)=={'closed_group','failed_finalizer','failed_finalizer_job',
        'published_index','publication','source_qualification','protocol','source_manifest','frozen_plan'},'evidence_inventory')
    need(all(reference(row)for row in evidence.values()),'evidence_reference')
    final=value.get('failed_finalizer_owned_job');need(closed(final)and final['returncode']!=0,'failed_finalizer_not_closed')
    cases=value.get('cases');need(type(cases)is list and [v.get('case_id')for v in cases]==plan['groups'][group-1]['condition_ids'],
        'all_original_ten')
    failures=0
    for row in cases:
        need(type(row.get('native_checks_passed'))is bool and row.get('native_accounted')is True,'native_not_accounted')
        need(type(row.get('transport_audit_complete'))is bool and type(row.get('reader_complete'))is bool,'reader_flags')
        need(closed(row.get('inner_job'))and closed(row.get('outer_job')),'native_jobs_not_closed')
        if row['native_checks_passed']:
            need(natural(row['inner_job'])and natural(row['outer_job']),'positive_native_has_failed_job')
        else:failures+=1
        for key in ('native_pointer','native_result','inner_job_record','outer_job_record','capacity_ticket'):
            need(reference(row.get(key)),'case_reference_'+key)
        need(re.fullmatch('[0-9a-f]{64}',row.get('native_manifest_sha256',''))is not None,'native_manifest')
        settlement=row.get('capacity_settlement')
        need(type(settlement)is dict and set(settlement)=={'state','actual_bytes','requested_bytes'}and
            settlement['state']=='committed'and type(settlement['actual_bytes'])is int and settlement['actual_bytes']>=0 and
            type(settlement['requested_bytes'])is int and settlement['requested_bytes']>0 and
            settlement['actual_bytes']<=settlement['requested_bytes'],'capacity_not_settled')
        state=row.get('reader_state');need(state in ('not_started','closed_failed','closed_complete'),'reader_state')
        if state=='not_started':need(row['reader_complete']is False and 'reader_owned_job'not in row,'unstarted_reader_promoted')
        else:
            need(closed(row.get('reader_owned_job')),'reader_job_open')
            if state=='closed_complete':need(row['reader_complete']is True and natural(row['reader_owned_job']),'reader_not_complete')
            else:need(row['reader_complete']is False,'failed_reader_promoted');failures+=1
        need(row.get('retained_data_completeness')=='not_attested_by_this_receipt','retained_data_promoted')
        need(row.get('loaded_native_files_capture')in ('present_in_original_process_result','absent_in_original_process_result'),
            'capture_scope')
    need(failures>0,'no_technical_failure')
    return True
