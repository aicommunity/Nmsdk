"""A closed technical failure review is distinct from a successful first group."""
from copy import deepcopy
ROOT='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
KIND='axone_main_p6_closed_timeout_technical_review'

def need(v,reason):
    if not v:raise ValueError('main_p6_timeout_review_'+reason)

def review(first_ids,group,legacy,partial,models):
    need(type(first_ids)is list and len(first_ids)==len(set(first_ids))==10,'ten_original_ids')
    need(group['finished']is True and group['native_group_complete']is False and group['all_owned_worker_jobs_closed']is True
        and group['root_commit']==ROOT,'original_closed_negative_group')
    need(legacy['finished']is True and legacy['complete']is False and legacy['batches']==[] and legacy['completed_groups']==0 and
        'original_first_group_owner_failed_no_automatic_retry'in legacy['error'],'legacy_owner_closed_without_dispatch')
    need(type(partial)is list and len(partial)==10 and [r['case_id']for r in partial]==first_ids,'exact_audited_cases')
    need(models['kind']=='axone_retained_p6_post_cal_models_audit' and models['complete']is True and models['finished']is True and
        models['models_executed']is False and models['native_cold_import_verified']is False and
        [r['case_id']for r in models['cases']]==first_ids,'ten_postcal_graphs')
    for r in partial:
        need(r['kind']=='axone_retained_partial_main_evaluation_analysis' and r['analysis_complete']is True and
            r['numeric_identity_audit_complete']is True and r['original_runtime_root']==ROOT,'complete_partial_reader')
        need(all(r[k]is False for k in ('model_executed','new_training','new_calibration','native_execution_verified',
            'complete_test_attested','classification_attested'))and r['original_failure_preserved']is True and
            r['original_runtime_provenance_status_unchanged']is True,'no_failed_native_promotion')
        process=r['original_process']
        need(process['execution']=='timeout' and process['validity']=='provenance_missing' and process['all_processes_closed']is True
            and process['wall_seconds']>=19580 and process['cooperative_capture']!='completed','exact_timeout_not_scientific_failure')
        need(r['actual_windows']==len(r['checked_windows']) and r['actual_samples']==r['actual_windows']*30001 and
            r['actual_windows']+len(r['missing_windows'])==283 and r['calibration']['state']=='NoMeasuredGap' and
            r['calibration']['confirmed']is False,'measured_original_prefix_and_missing_tail')
    windows=sum(r['actual_windows']for r in partial);missing=sum(len(r['missing_windows'])for r in partial)
    need(windows==2283 and missing==547,'original_inventory')
    return dict(kind=KIND,schema_version=1,complete=True,original_runtime_root=ROOT,original_first_group_ids=deepcopy(first_ids),
        first_group_scientific_evaluation_complete=False,first_group_success_review_issued=False,
        original_native_provenance_unknown=True,original_failures_preserved=True,retained_windows=windows,missing_windows=missing,
        remaining_conditions_eligible_for_separate_admission=True,remaining_groups_execution_authorized=False,
        missing_window_execution_authorized=False,new_training_authorized=False,
        scope='Closed technical timeout with retained complete prefixes; independent unstarted conditions require a new explicit admission')

def propose_wall_profile(config,technical_review,start_state):
    """Propose a new wall ceiling; do not mutate old declarations or issue a ticket."""
    need(technical_review.get('kind')==KIND and technical_review.get('complete')is True and
        technical_review.get('first_group_success_review_issued')is False and
        technical_review.get('remaining_groups_execution_authorized')is False,'typed_technical_review')
    need(config['id']not in technical_review['original_first_group_ids'],'never_repeat_first_group')
    need(type(start_state)is dict and set(start_state)=={'permanent_claim_exists','native_output_exists','execution_receipt_exists'}and
        all(v is False for v in start_state.values()),'only_never_started_condition')
    original=config['execution_limits'];need(type(original['maximum_wall_seconds'])is int and 0<original['maximum_wall_seconds']<86400,'old_ceiling')
    proposed=deepcopy(original);proposed['maximum_wall_seconds']=86400
    return dict(kind='axone_main_p6_unstarted_wall_profile_proposal',schema_version=1,condition_id=config['id'],
        original_limits=deepcopy(original),proposed_limits=proposed,execution_authorized=False,scientific_condition_modified=False,
        original_configuration_must_remain_immutable=True,search_and_presentation_budgets_unchanged=True)
