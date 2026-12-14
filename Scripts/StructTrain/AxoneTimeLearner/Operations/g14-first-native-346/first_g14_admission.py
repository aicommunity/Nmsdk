"""Admit only the never-started P6 g14 after its closed memory preflight."""
ROOT='b80d969ba8fdd93227673bb6a48047aa28b70c42'
NAME='peer-main-b80d969b-g14-n14-01'
ATTEMPTS=tuple('peer-main-b80d969b-'+str(i)+'-01' for i in range(140,150))


def need(value,reason):
    if not value:
        raise ValueError('first_g14_'+reason)


def admit(value):
    old,ledger,seen=value['original'],value['old_ledger'],value['observed_group']
    need(old['kind']=='axone_peer_main_group_execution' and old['finished'] is True and
        old['complete'] is False and old['models_executed'] is None and old['group_ordinal']==14 and
        old['execution_node']=='RYZEN7-5825U' and old['compiled_root_commit']==ROOT and
        old['training_repeated'] is False and old['original_g00_repeated'] is False and
        old['error'].rstrip().endswith('ValueError: peer_main_evaluation_group_actual_memory'), 'original_failure')
    need(ledger['allocations']==[] and value['old_registry_groups']==0,'old_registry_was_empty')
    need(seen['finished'] is True and seen['group_exit_observed'] is True and seen['returncode']==1 and
        seen['pid']==26900 and seen['process_times']['creation_filetime']=='134411425676563182' and
        seen['process_times']['exit_filetime']=='134411425960090296','original_process_not_closed')
    need(value['old_native_directory_exists'] is False and value['old_group_identity_live'] is False and
        value['verified_shared_volume'] is True,'actual_no_start_observation')
    rows=value['rows'];expected=value['expected_condition_ids']
    need(len(rows)==len(expected)==len(set(expected))==10 and [r['case_id'] for r in rows]==expected and
        tuple(r['attempt_id'] for r in rows)==ATTEMPTS,'exact_first_ten')
    need(all(r['started_exists'] is False and r['local_native_exists'] is False and
        r['central_native_exists'] is False for r in rows),'a_native_was_already_started')
    need(all(r['runtime_verified'] is True and r['manifest_verified'] is True for r in rows),'prepared_runtime_not_verified')
    return dict(kind='axone_g14_first_native_continuation_admission',schema_version=1,
        compiled_root=ROOT,group_name=NAME,attempt_ids=list(ATTEMPTS),
        original_native_started=False,previous_training_repeated=False,
        original_primary_claims_released=False,new_native_retry_allowed=False,
        original_negative_result_preserved=True,scientific_execution_attested=False)
