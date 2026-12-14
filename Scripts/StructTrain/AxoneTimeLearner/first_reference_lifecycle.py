"""Close actual execution and quantity evidence without converting a failed wave into success."""
import json


def need(condition, reason):
    if not condition:raise ValueError('first_reference_pipeline_'+reason)


def closed_execution(job, terminal, expected_root, expected_count):
    need(job['kind']=='axone_windows_owned_worker_result' and job['validity']=='valid' and
        job['all_processes_closed'] is True and job['descendants_terminated'] is False and job['child_resumed'] is True and
        (job['execution'],job['returncode']) in (('completed',0),('process_error',1)), 'outer_job_not_closed')
    need(terminal['kind']=='axone_server15_native_gate' and terminal['complete'] is True and
        terminal['source_commit']==expected_root and terminal['expected_cases']==expected_count and
        terminal['partition']=='all' and terminal['selected_test_id'] is None and
        type(terminal['native_checks_passed']) is bool, 'native_terminal_scope')
    need(job['returncode']==(0 if terminal['native_checks_passed'] else 1),'outer_harness_status')
    return dict(native_harness_passed=terminal['native_checks_passed'],execution_closed=True,
                scientific_success_attested=False)


def committed_allocation(row, ticket, pointer, *, expected_attempt, expected_case, expected_root, ticket_record):
    need(row['state']=='committed' and row['attempt_id']==expected_attempt and row['case_id']==expected_case and
        row['root_commit']==expected_root and row['token']==ticket['token'] and
        json.loads(row['ticket_record'])==ticket_record, 'quantity_row_not_committed')
    need(ticket['kind']=='axone_main_disk_reservation' and ticket.get('purpose','native')=='native' and
        ticket['attempt_id']==expected_attempt and ticket['case_id']==expected_case and ticket['root_commit']==expected_root and
        ticket['storage_id']==pointer['archive_id'] and ticket['volume_serial']==pointer['volume_serial'] and
        ticket['reserved_bytes']==row['requested'], 'quantity_ticket_binding')
    need(pointer['kind']=='axone_server15_archive_pointer' and pointer['attempt_relative']=='NativeChecks/'+expected_attempt and
        pointer['status']['role']=='native' and pointer['status']['process_closure']=='bound_windows_job_closed' and
        row['actual']==pointer['total_bytes'] and row['actual']<=row['requested'] and
        json.loads(row['closure_record'])==pointer, 'quantity_closure_binding')
    return dict(quantity_settlement_verified=True,actual_primary_bytes=row['actual'],token=ticket['token'])


def attest_reading(parsed, before, after, quantity):
    need(before==after and before['full_archive_verified'] is True, 'whole_archive_changed')
    need(quantity['quantity_settlement_verified'] is True, 'quantity_not_verified')
    need(parsed['primary_evidence_consistent'] is True and parsed['conditions']==7 and parsed['samples_read']==4207 and
        parsed['execution_attested'] is False and parsed['full_seal_verified'] is False and
        parsed['quantity_settlement_verified'] is False and parsed['training_attested'] is False and
        parsed['classification_evaluated'] is False and parsed['profile_selected_automatically'] is False and
        parsed['potential_units']=='arbitrary_model_units' and parsed['full_P8_accepted'] is False, 'numeric_reading_scope')
    return dict(parsed,execution_attested=True,full_seal_verified=True,quantity_settlement_verified=True,
                quantity_evidence=quantity,full_P8_accepted=False,training_attested=False)
