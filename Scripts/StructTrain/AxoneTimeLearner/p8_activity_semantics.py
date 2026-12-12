"""Activity-specific source contract; no models, claims or runtime authority."""
import copy
import hashlib
import json


def need(value,reason):
    if not value:raise ValueError('p8_activity_'+reason)


def validate_source(row,raw):
    need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==
         {k:row['source'][k] for k in ('bytes','sha256')},'exact_prespecified_source')
    source=json.loads(raw);span=row['span_ms'];initial=row['initial'];method=row['method']
    need(span in (25,50,100,200,480) and initial in ('uniform','hetero') and
         method in ('activity_plastic','activity_frozen'),'declared_activity_factors')
    case=f'p8s_span{span}_r01_same_o7_{initial}_{method}_seq'
    need(row['case_id']==source['id']==case and row['pair_id']==f'span{span}_{initial}_activity',
         'source_and_pair_identity')
    b=source['training_binding'];p=b['physical_and_algorithm_parameters'];targets=b['receiver_targets']
    need(source['schedule']=='complete_sessions' and b['receiver_count']==1 and len(targets)==1 and
         b['initial']==initial and b['method']==method and b['frequency_hz']==20000 and
         b['end_tick']==30000 and b['M']==4,'unchanged_training_scope')
    t=targets[0]
    need(t['receiver_id']=='R01' and t['target_sample_id']=='matrix_7' and
         t['teacher_enabled'] is False and t['local_feedback_enabled'] is True and
         t['plasticity_enabled'] is (method=='activity_plastic') and
         t['maximum_presentations']==128 and t['learning_presentations']==120,
         'activity_feedback_without_teacher')
    need(p['source']['generator']=='NPulseGeneratorTransit' and p['source']['dataset']=='NDatasetMatrix' and
         p['axon']['source_packet_routing']=='entire unchanged packet on every path' and
         p['maximum_presentations']==128 and p['learning_presentations']==120,'ordinary_full_burst_source')
    need(source['runtime_execution_allowed'] is False and source['actual_native_execution_performed'] is False and
         source['actual_resource_ticket'] is None,'source_is_not_runtime_admission')
    return source


def scientific_pair_image(source):
    """Only training physics/data, Cal and Test; exclude method-specific IDs."""
    b=source['training_binding'];t=copy.deepcopy(b['receiver_targets'][0]);t.pop('plasticity_enabled')
    return dict(target=t,physical=b['physical_and_algorithm_parameters'],corpus=b['corpus'],panel=b['panel'],
                calibration=source['calibration_declaration'],evaluation=source['source_evaluation_record'])


def validate_queue(queue,raw_source):
    need(queue['kind']=='axone_P8_prespecified_activity20_queue' and len(queue['cases'])==20 and
         queue['Native_allowed'] is queue['new_tickets_allowed'] is queue['first_claim_consumption_allowed'] is
         queue['scientific_dispatch_admitted'] is queue['existing_teacher_dispatcher_reuse_allowed'] is False,
         'preparation_only_queue')
    cases=queue['cases'];need(len({r['case_id'] for r in cases})==20,'unique_twenty_cases')
    pairs={}
    for row in cases:
        value=validate_source(row,raw_source(row['source']['workspace_path']))
        pair=pairs.setdefault(row['pair_id'],{});need(row['method'] not in pair,'unique_pair_method')
        pair[row['method']]=scientific_pair_image(value)
    need(len(pairs)==10 and all(set(p)=={'activity_plastic','activity_frozen'} and
         p['activity_plastic']==p['activity_frozen'] for p in pairs.values()),'paired_science_equal_except_plasticity')
    return dict(complete=True,cases=20,pairs=10,Native_executed=False,scientific_dispatch_admitted=False)


def validate_runtime_science(row,source_raw,actual):
    """Check a promoted case without granting runtime/resource authority.

    Runtime admission legitimately adds physical execution keys and tickets.
    Those fields require the separate capacity/ownership/runtime verifier.
    All scientific fields, including exact binary64 and labels, stay equal.
    """
    source=validate_source(row,source_raw)
    for field in ('id','factors','schedule','topology','training_binding',
                  'calibration_declaration','source_evaluation_record'):
        # Compare canonical JSON bytes: Python numeric equality would accept
        # an integer in place of a float and would conflate signed zeros.
        image=lambda value:json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        need(image(actual[field])==image(source[field]),'runtime_science_unchanged_'+field)
    need(actual['runtime_execution_allowed'] is True and
         actual['independent_Test_available_to_training'] is False,'separate_runtime_role_without_Test')
    return dict(complete=True,case_id=row['case_id'],scientific_fields_preserved=True,
                runtime_authority_verified=False,resource_authority_verified=False,Native_executed=False)


def read_activity_parent(root,row,source_raw,actual,output,*,parent_reader,original_store_root):
    """Full numerical reader adapter; caller must verify sealed capture first."""
    validate_runtime_science(row,source_raw,actual)
    need(type(original_store_root) is str and bool(original_store_root),'explicit_preserved_original_store_root')
    result=parent_reader.read_parent(root,actual,output,original_store_root=original_store_root)
    need(result['complete'] is result['whole_TrainCal_data_semantics_read'] is True and
         result['case_id']==row['case_id'] and result['models_executed'] is
         result['independent_Test_performed'] is result['full_P8_accepted'] is False,
         'whole_activity_TrainCal_without_unearned_Test')
    return result
