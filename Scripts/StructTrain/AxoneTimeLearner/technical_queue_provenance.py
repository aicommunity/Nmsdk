"""Read the immutable 250 -> 272 metadata handoff without admitting P6/P7."""
import re
from pathlib import Path
IMPLEMENTATION='f02524043ebde5ddd699bdcb5843dff7d31b5965'
PREVIOUS='23eb8c3bd86a2ba7d3d4e65f1834786e20a3d431'
EXTRA_EVIDENCE=(
    'peer-main-queue250-authority-n15-01/result.json',
    'technical-queue272-source-qualification-01/result.json',
    'technical-queue272-source-owner-01/result.json',
    'technical-queue272-fence-01/result.json',
    'E:/Nmsdk-AxoneTimeLearner-Data/Reviews/technical-queue272-fence-01/result.json',
    'technical-queue272-handoff-owner-01/result.json',
    'E:/Nmsdk-AxoneTimeLearner-Data/Reviews/technical-group271-02/technical-closure.json',
    'E:/Nmsdk-AxoneTimeLearner-Data/Reviews/technical-group271-02/result.json',
    'technical-queue272-source-qualification-01/source-files.json',
    'technical-queue272-fence-01/tickets-inventory.json',
    'technical-queue272-fence-01/claims-inventory.json')
CLOSURE_RECORD=dict(bytes=48287,sha256='e1388737e46d9bb5ed7098906a6b567d445a0db4e79beb0d965f2a09fc0222e4')
def need(value,why):
    if not value:raise ValueError('technical_queue_provenance_'+why)
def natural(j):
    return type(j)is dict and j.get('execution')=='completed'and j.get('validity')=='valid'and type(j.get('returncode'))is int and j['returncode']==0 and j.get('all_processes_closed')is True and j.get('descendants_terminated')is False
def reference(r):
    return type(r)is dict and set(r)=={'path','bytes','sha256'}and type(r['path'])is str and type(r['bytes'])is int and 0<r['bytes']<=1024**2 and type(r['sha256'])is str and re.fullmatch('[0-9a-f]{64}',r['sha256'])is not None
def short(r):return{k:r[k]for k in('bytes','sha256')}
def paths(control):return [Path(name)if Path(name).is_absolute()else Path(control)/name for name in EXTRA_EVIDENCE]
def validate(queue,documents,records,*,control,expected_cases,queue_source,science,compiled):
    need(len(documents)==len(records)==11,'eleven_actual_records')
    need(all(reference(r)and r['path']==str(p)for r,p in zip(records,paths(control))),'exact_evidence_paths')
    old,qualified,source_owner,fence,fence_job,handoff,closure,closure_job,inventory,tickets,claims=documents
    need(queue.get('kind')=='axone_peer_main_dynamic_queue'and queue.get('queue_source_commit')==queue_source and queue.get('scientific_producer_root')==science and
        queue.get('compiled_root_commit')==compiled and queue.get('authority_implementation_commit')==IMPLEMENTATION and
        queue.get('predecessor_authority_implementation')==PREVIOUS and queue.get('predecessor')==records[0]and
        queue.get('predecessor_authority_provenance')==old.get('predecessor')and queue.get('successor_fence')==records[3],'same_scientific_successor')
    for key in('technical_queue_handoff_only','metadata_pipeline_recovery_only','original_failed_authorities_preserved','technical_outcomes_preserved',
               'full_numeric_reading_still_required_for_every_group','original_runtime_uncertainty_preserved'):
        need(queue.get(key)is True,'required_'+key)
    for key in('models_executed_by_authority','training_repeated','original_g00_repeated','native_retries_allowed','scientific_matrix_complete','complete'):
        need(queue.get(key)is False,'promotion_'+key)
    need(qualified.get('kind')=='axone_technical_queue_successor_source_qualification'and qualified.get('finished')is True and qualified.get('complete')is True and
        qualified.get('producer_source_commit')==IMPLEMENTATION and type(qualified.get('source_tests_passed'))is int and qualified['source_tests_passed']==50 and
        qualified.get('actual_Windows_fence_fixtures')==2 and qualified.get('actual_g06_technical_receipt_verified')is True and
        qualified.get('compiled_source_unchanged')is True and qualified.get('legacy_authority_sources_unchanged')is True and
        qualified.get('source_projection_unchanged')is True and qualified.get('source_inventory')==records[8]and natural(qualified.get('test_owned_job')),'source_qualification')
    need(all(qualified.get(k)is False for k in('models_executed','real_authority_fenced','queue_modified','dispatch_tickets_created')),'source_has_no_production_actions')
    checks=qualified.get('tests',{})
    need(checks.get('complete')is True and checks.get('tests_run')==50 and all(checks.get(k)==0 for k in('failures','errors','skipped'))and checks.get('actual_Windows_fence_fixtures')==2,'source_actual_tests')
    need(source_owner.get('kind')=='axone_technical_queue272_bounded_source_owner'and source_owner.get('finished')is True and source_owner.get('complete')is True and
        source_owner.get('models_executed')is False and natural(source_owner.get('owned_job'))and source_owner.get('qualification')==qualified,'source_owner')
    need(fence.get('kind')=='axone_peer_main_technical_queue_handoff'and fence.get('finished')is True and fence.get('complete')is True and
        fence.get('producer_source_commit')==IMPLEMENTATION and fence.get('predecessor')==records[0]and fence.get('tickets_inventory')==records[9]and fence.get('claims_inventory')==records[10],'exact_fence_records')
    need(all(fence.get(k)is False for k in('models_stopped','Native_repeated','old_result_modified','dispatch_tickets_modified','claims_modified'))and
        all(fence.get(k)is True for k in('old_authority_stopped','same_process_handle_used','no_worker_children_verified','console_closed_naturally','original_files_preserved','last_bin_ref_preserved')),'metadata_only_fence')
    target=fence['target'];identity=target['identity'];times=target['same_handle_exit_times']
    need(target.get('pid')==5304 and target.get('expected_creation_unix_ms')==1796528843414 and
        identity.get('creation_filetime')==times.get('creation_filetime')and str(times.get('exit_filetime','')).isdigit()and
        int(times['exit_filetime'])>int(times['creation_filetime'])and int(identity['creation_filetime'])//10000-11644473600000==1796528843414,'same_handle_exit')
    console=fence.get('console_identity',{})
    need(fence.get('console_pid')==6772 and str(console.get('creation_filetime','')).isdigit()and int(console['creation_filetime'])//10000-11644473600000==1796528843468,'original_console')
    captured=fence['retained_process_proof']['documents']
    need(captured['predecessor']==records[0]and captured['tickets']==tickets and captured['claims']==claims and
        type(inventory)is dict and len(inventory)>0 and all(type(v)is dict and set(v)=={'bytes','sha256'}for v in inventory.values()),'preserved_inventories')
    need(natural(fence_job)and handoff.get('kind')=='axone_technical_queue272_handoff_owner'and handoff.get('finished')is True and handoff.get('complete')is True and
        handoff.get('models_stopped')is False and handoff.get('fence_owned_job')==fence_job and handoff.get('fence_record')==records[3]and
        handoff.get('registration_returncode')==0,'closed_handoff_owner')
    # This is the exact already audited receipt271, not a second archive audit.
    need(short(records[6])==CLOSURE_RECORD and natural(closure_job),'accepted_technical_receipt')
    need(closure.get('kind')=='axone_peer_main_technical_group_closure'and closure.get('group_ordinal')==6 and closure.get('execution_node')=='AQUA3060'and
        closure.get('compiled_root_commit')==compiled and closure.get('scientific_producer_root')==science and
        all(closure.get(k)is True for k in('finished','complete','execution_accounted','all_owned_native_jobs_closed','all_finalizer_reader_jobs_closed'))and
        all(closure.get(k)is False for k in('models_executed','training_repeated','native_retried','original_g00_repeated','native_checks_attested',
            'full_numeric_reading_attested','classification_attested','scientific_matrix_complete')),'technical_is_not_scientific')
    rows=queue.get('groups');need(type(rows)is list and 8<=len(rows)<=25,'assigned_groups')
    ordinals=[r['group_ordinal']for r in rows];need(ordinals==list(range(1,len(rows)+1)),'unique_contiguous_groups')
    for row in rows:
        ordinal=row['group_ordinal'];need(row['condition_ids']==expected_cases[ordinal*10:(ordinal+1)*10]and row['execution_node']in('AQUA3060','MINIPC','RYZEN7-5825U')and
            row['phase']in('bootstrap','published','reading','review','complete','technical_closed'),'original_conditions')
    by_id={r['group_ordinal']:r for r in rows}
    for prior in old['groups']:
        actual=by_id[prior['group_ordinal']]
        need(all(actual[k]==prior[k]for k in('group_ordinal','execution_node','condition_ids')),'original_assignments')
        if prior['phase']=='complete':need(actual==prior,'completed_original_group_changed')
    g06=by_id[6]
    need(g06['phase']=='technical_closed'and g06['execution_node']=='AQUA3060'and g06.get('technical_closure_reference')==records[6]and
        g06.get('technical_closure_evidence')==closure and g06.get('technical_closure_owned_job')==closure_job and
        [r['case_id']for r in closure['cases']]==expected_cases[60:70],'g06_original_negative_retained')
    return dict(authority_metadata_verified=True,scientific_matrix_complete=False,P7_scientific_admitted=False,models_executed=False)
