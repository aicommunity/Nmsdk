"""P1 inventory and outcome accounting; fixtures never stand for model runs."""
from __future__ import annotations
from collections import Counter
from pathlib import Path
from . import conduction_execution as x
from .conduction_envelope_audit import repeat_summary

PIPELINE='axone_conduction_independent_reader_dispatch'
BATCH='axone_conduction_matrix_dispatch'
FIELDS=('id','family','carrier','frequency_hz','segments','delay_s','cold_repeat_group','cold_repeat_index')
CONFIG=x.r.e.BASE+'protocols/P1-conduction-matrix-dispatch-v1.json'


def configuration(source):
    e=x.r.e
    return dict(kind='axone_conduction_matrix_dispatch_contract',schema_version=1,
        runtime_execution_allowed=False,bound_runtime_and_current_profile_controls_required=True,
        conditions=468,ordered_condition_groups=partitions(v['id'] for v in e.cases(source)),
        native_parallelism=10,final_native_group_size=8,reader_parallelism=1,
        reader_memory_bytes=2*x.GIB,reader_maximum_processes=4,reader_wall_seconds=1800,
        reader_metadata_bytes=x.META,matrix_metadata_bytes=x.META,
        existing_primary_capture_must_not_be_reexecuted=True,failed_scientific_conduction_is_valid_outcome=True,
        missing_or_invalid_capture_is_not_conduction_loss=True,independent_random_repeats=False,
        source_records=[e.source_record(source,e.SCRIPTS+n) for n in ('conduction_matrix.py','run_conduction_reader.py',
            'run_conduction_group_batch.py','Analyze-Server15ConductionEnvelope.py')],
        model_execution_performed=False,scientific_result=None)


def partitions(ids):
    ordered=sorted(ids)
    x.h.need(len(ordered)==len(set(ordered))==468,'conduction_matrix_exact_inventory')
    return [ordered[i:i+10] for i in range(0,468,10)]


def reader_number(only,number):
    x.h.need(type(only) is bool and type(number) is int and 1<=number<=99 and only==(number>=2),
             'conduction_reader_explicit_analysis_retry')


def require_closed_readers(data,attempt):
    for folder in (data/'Experiments').glob('pipeline-'+attempt+'-reader-*'):
        state=x.h.read(folder/'result.json')
        if state.get('reader_started') is True:
            path=folder/'reader-job/result.json'
            x.h.need(path.is_file() and x.h.read(path).get('all_processes_closed') is True,
                     'conduction_reader_prior_closure_unknown')
        else:x.h.need(state.get('finished') is True,'conduction_reader_prior_not_terminal')


def checked_row(result,case,root,native_sha,producer_sha):
    x.h.need(result.get('kind')=='axone_conduction_operating_envelope_analysis' and
        result.get('analysis_complete') is True and result.get('source_commit')==root and
        result.get('condition_id')==case['id'] and result.get('native_manifest_sha256')==native_sha and
        result.get('producer_sha256')==producer_sha,'conduction_reader_result_binding')
    row=result['row']
    x.h.need(row.get('capture_valid') is True and all(row.get(k)==case[k] for k in FIELDS),
             'conduction_reader_scientific_condition_changed')
    return row


def failed_row(case,stage,error):
    x.h.need(stage in ('native','reader') and isinstance(error,str) and bool(error),'conduction_matrix_failure_reason')
    return {**{k:case[k] for k in FIELDS},'capture_valid':False,'failure_stage':stage,'error':error}


def checked_pipeline(state,case_id,root,producer_sha):
    x.h.need(state.get('kind')==PIPELINE and state.get('root_commit')==root and
        state.get('condition_id')==case_id and state.get('producer_sha256')==producer_sha and
        state.get('finished') is True and type(state.get('analysis_complete')) is bool,
        'conduction_matrix_reader_dispatch_binding')
    x.h.need(state.get('all_owned_reader_processes_closed') is True or state.get('reader_started') is False,
             'conduction_matrix_unresolved_reader')
    if state['analysis_complete']:
        x.h.need(state.get('reader_started') is True and state.get('all_owned_reader_processes_closed') is True and
            state.get('model_executed') is False,'conduction_matrix_reader_not_independent_or_closed')
    return state


def summarize(cases,rows):
    expected={v['id']:v for v in cases}
    x.h.need(len(cases)==len(expected)==468 and len(rows)==468 and
        len({v['id'] for v in rows})==468 and {v['id'] for v in rows}==set(expected),
        'conduction_matrix_missing_or_duplicate_outcome')
    for row in rows:
        case=expected[row['id']]
        x.h.need(all(row.get(k)==case[k] for k in FIELDS) and type(row.get('capture_valid')) is bool,
                 'conduction_matrix_outcome_condition_changed')
        if row['capture_valid']:
            x.h.need(type(row.get('association',{}).get('complete_one_to_one')) is bool and
                isinstance(row.get('csv_sha256'),str) and len(row['csv_sha256'])==64,'conduction_matrix_valid_capture_fields')
        else:
            x.h.need(row.get('failure_stage') in ('native','reader') and isinstance(row.get('error'),str) and
                bool(row['error']) and 'association' not in row,'conduction_matrix_invalid_capture_not_conduction_loss')
    repeats=repeat_summary(rows)
    families=[]
    for family in sorted({v['family'] for v in cases}):
        selected=[v for v in rows if v['family']==family]
        valid=[v for v in selected if v['capture_valid']]
        families.append(dict(family=family,declared_conditions=len(selected),valid_captures=len(valid),
            complete_conduction=sum(v['association']['complete_one_to_one'] for v in valid),
            valid_conduction_losses=sum(not v['association']['complete_one_to_one'] for v in valid),
            invalid_captures=len(selected)-len(valid)))
    return dict(**repeats,families=families,invalid_capture_stages=dict(Counter(v['failure_stage'] for v in rows if not v['capture_valid'])),
        conduction_matrix_complete=repeats['valid_captures']==468,all_declared_conditions_accounted=True,
        full_P1_accepted=False,learning_performed=False,classification_evaluated=False)
