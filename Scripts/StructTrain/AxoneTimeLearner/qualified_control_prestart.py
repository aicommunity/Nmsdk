"""Finite metadata corrections of proven never-started physical controls."""
import json
from pathlib import Path
import qualified_axone_runtime as q
ORIGINAL='7fbf822c4578ddfebb80e93a7cd6ed9d378d5785'
PROOF='Dispatch/QualifiedRuntimeControl/prestart-inventory-projection-v1.json'
PARALLEL_PROOF='Dispatch/QualifiedRuntimeControl/prestart-archive-role-v3.json'
def verify(value,data,local,primary):
    q.need(value['execution_node']in('AQUA3060','MINIPC','RYZEN7-5825U')and value['reservation_root_commit']==ORIGINAL,'finite_control_recovery_scope')
    path=q.reference(data,value['prestart_recovery']);q.need(value['prestart_recovery']['archive_relative']==PROOF,'finite_control_recovery_proof_path')
    proof=q.read(path)
    predecessor=value['producer_root_commit']
    if value.get('metadata_revision')=='archive-role-v3':
        correction=q.read(q.reference(data,value['parallel_prestart_recovery']))
        q.need(value['parallel_prestart_recovery']['archive_relative']==PARALLEL_PROOF and
            correction['kind']=='axone_qualified_control_parallel_archive_prestart_recovery'and correction['complete']is True and
            correction['models_executed']is False and correction['all40_native_attempts_not_started']is True and
            correction['new_source_commit']==value['producer_root_commit']and correction['primary_claims_released']is False and
            correction['execution_limits_modified']is False,'parallel_prestart_scope')
        predecessor=correction['previous_source_commit'];q.need(predecessor=='16ff659ada0b29c0827a2f1b73fa68210b45b6c9','parallel_prestart_predecessor')
        rows=[r for r in correction['cases']if r['attempt_id']==value['attempt_id']]
        q.need(value['control_role']!='serial'and len(correction['cases'])==40 and len(rows)==1 and
            rows[0]['primary_claim']==value['primary_claim']and rows[0]['capacity_ticket']==value['capacity_ticket'],'parallel_prestart_same_primary')
        for label in q.ROLE_RECOVERY_LABELS:q.control_native_pointer(data,label)
    q.need(proof['kind']=='axone_qualified_control_inventory_prestart_recovery'and proof['complete']is True and proof['models_executed']is False and
        proof['all_native_attempts_not_started']is True and proof['original_source_commit']==ORIGINAL and proof['new_source_commit']==predecessor and
        proof['primary_claims_released']is False and proof['execution_limits_modified']is False,'finite_control_recovery_evidence')
    rows=[r for r in proof['cases']if r['attempt_id']==value['attempt_id']]
    q.need(len(proof['cases'])==44 and len(rows)==1 and rows[0]['primary_claim']==value['primary_claim']and rows[0]['capacity_ticket']==value['capacity_ticket'],'finite_control_recovery_same_primary')
    failures=[r for r in proof['failures']if r['execution_node']==value['execution_node']]
    q.need(len(failures)==1,'finite_control_recovery_actual_node_failure');failure=failures[0];job=failure['closed_worker']
    q.need(job['execution']=='process_error'and job['validity']=='valid'and job['returncode']==1 and
        job['all_processes_closed']is True and job['descendants_terminated']is False,'finite_control_recovery_closed_preflight')
    error=q.reference(data,failure['stderr']);q.need(failure['expected_error']in error.read_text(),'finite_control_recovery_exact_failure')
    q.need(not Path(primary).with_suffix('.started.json').exists()and not(Path(local)/'NativeChecks'/value['attempt_id']).exists()and
        not(Path(data)/'NativeChecks'/value['attempt_id']).exists(),'finite_control_recovery_no_started_native')
    return proof
