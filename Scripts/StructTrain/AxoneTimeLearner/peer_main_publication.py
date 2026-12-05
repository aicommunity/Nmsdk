"""Authority-only evidence and immutable contract helpers for peer main P6."""
import copy,json,re
from pathlib import Path
from xml.etree import ElementTree as ET
import peer_main_evaluation as p
import qualified_axone_runtime as q
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
NODES={'AQUA3060':'n15','MINIPC':'n08','RYZEN7-5825U':'n14'}
DECLARATIONS=p.BASE+'execution/peer-main-first-execution-v1/'
DECLARATION_BIN='5f70c04e2683d2b3af0788197fd08933ef4582a0'

def reference(data,path):return dict(archive_relative=Path(path).relative_to(data).as_posix(),**q.record(path))

def handoff_valid(value):
    p.need(value.get('kind')=='axone_peer_main_exclusive_legacy_handoff'and value.get('finished')is True and value.get('complete')is True and
        value.get('models_executed')is False and value.get('legacy_waiter_terminal')is True and value.get('original_group_jobs_closed')is True and
        value.get('legacy_claims_released')is False and value.get('no_process_stopped')is True,'publication_legacy_handoff_scope')
    tasks=value['tasks'];p.need(len(tasks)==2 and {t['task']for t in tasks}==
        {'AX211-Compiled-Bound-P6-Continuation-01','AX211-Main-P6-After-First-Group-01'}and
        all(t['state']==3 and t['last_result']==1 and t['running_instances']==0 and t['trigger_count']==0 for t in tasks),'publication_actual_terminal_tasks')
    jobs=value['owned_job_closures'];p.need(len(jobs)==2 and all(r['job']['all_processes_closed']is True and r['job']['execution']=='process_error'and
        r['job']['returncode']==1 and r['job']['descendants_terminated']is False and r['kernel_job_absent_in_current_interactive_session']is True for r in jobs),
        'publication_actual_closed_legacy_jobs')
    closures=value['original_native_closures'];p.need(len(closures)==10 and all(r['all_processes_closed']is True and r['original_failure_preserved']is True for r in closures),
        'publication_all_ten_original_closures')

def checked_file_record(row):
    path=Path(row['path']);p.need(q.record(path)=={k:row[k]for k in('bytes','sha256')},'publication_source_evidence_changed');return path

def node_evidence(data,node,seal):
    """Verify the peer's captured evidence on .15, without claiming local C: bytes."""
    p.need(node in NODES,'publication_known_node')
    local=q.load('main_peers','AQUA3060',data,reference(data,data/'Seals'/q.metadata_label('main_peers','AQUA3060')/'pointer.archive.json'))
    pointer_path=data/'Seals'/q.metadata_label('main_peers',node)/'pointer.archive.json'
    pointer=q._verified_pointer(data,pointer_path,seal);status=pointer['status'];e=status['process_evidence']
    p.need(status['role']=='native'and status['native_checks_passed']is True and status['process_closure']=='bound_windows_job_closed'and
        e['runtime_provenance']=='loaded_files_captured'and e['cooperative_capture']=='completed','publication_real_cpp33')
    folder=q.member(data,pointer['attempt_relative']);actual=q.read(folder/'result.json');rt=q.read(folder/'runtime.json');job=q.read(folder/'native-gate/process/result.json')
    recipe=q.read(folder/'source-protocol.json');tests=list(ET.parse(folder/'native-gate/native.xml').iter('testcase'))
    actual_node=rt.get('execution_node','AQUA3060'if node=='AQUA3060'else None)
    p.need(actual['expected_cases']==33 and actual.get('selected_test_id')is None and recipe==local['recipe']and
        rt['source_closure']==local['runtime']['source_closure']and actual_node==node,'publication_exact_cpp_recipe_and_node')
    p.need(len(tests)==33 and {r.get('classname')+'.'+r.get('name')for r in tests}==set(recipe['expected_test_ids'])and
        all(r.get('status')=='run'and r.get('result')=='completed'and not list(r.iter('failure'))and not list(r.iter('skipped'))for r in tests),'publication_all_cpp_cases')
    p.need(job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and not job['descendants_terminated']and
        q.read(folder/'runtime-files-before.json')==q.read(folder/'runtime-files-after.json')and
        q.inventory_values(q.read(folder/'runtime-files-before.json'))==local['files'],'publication_closed_cpp_and_same_executable_bytes')
    # Retain the actual peer fingerprint and manifest. The common .15 byte
    # inventory corroborates transport, not execution on the peer C: drive.
    context=dict(local,node=node,runtime=rt,metadata_pointer=pointer_path,metadata_folder=folder)
    numerical=data/'Seals'/('qc-b80d969b-'+NODES[node]+'-numerical-01')/'pointer.archive.json'
    q.numerical_admission(context,data,reference(data,numerical),seal)
    return context,reference(data,pointer_path),reference(data,numerical)

def group_identity(original,ordinal,node):
    groups=p.original_plan_valid(original)
    p.need(type(ordinal)is int and 1<=ordinal<=25 and node in NODES,'publication_group_identity')
    return dict(group_ordinal=ordinal,execution_node=node,condition_ids=copy.deepcopy(groups[ordinal]['condition_ids']))

def make_contract(original,declaration,review,first_ids,*,node,producer_root,producer_records,metadata,numerical,
    claim,ticket,execution_declaration,technical_review,handoff,fingerprint):
    value=dict(kind='axone_peer_main_native_contract',schema_version=1,compiled_root_commit=p.ROOT,runtime_profile='main_peers',
        protocol_id=p.PROFILE,execution_node=node,case_id=original['id'],attempt_id=p.label(declaration['ordinal']),
        expected_test_ids=[p.PREFIX+original['id']],execution_limits=copy.deepcopy(declaration['execution_limits']),
        condition_record=copy.deepcopy(declaration['original_configuration_record']),training_binding=copy.deepcopy(original['training_binding']),
        training_repeated=False,native_retries_allowed=False,maximum_parallel_native_workers=10,producer_root_commit=producer_root,
        producer_records=copy.deepcopy(producer_records),runtime_fingerprint=fingerprint,metadata_pointer=metadata,numerical_admission_pointer=numerical,
        primary_claim=claim,capacity_ticket=ticket,execution_declaration=execution_declaration,technical_review=technical_review,legacy_handoff=handoff)
    p.contract_valid(value,original,declaration,review,first_ids);return value

def commit_native_once(pool,ticket,proof):
    """Metadata repair may re-read an already committed identical closure."""
    with pool.transaction()as db:
        row=db.execute('SELECT state,actual,closure_record FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
        p.need(row is not None,'publication_capacity_allocation_missing')
        if row['state']=='committed':
            p.need(row['actual']==proof['total_bytes']and json.loads(row['closure_record'])==proof,'publication_committed_native_changed')
            return dict(already_committed=True,actual_bytes=row['actual'])
    return pool.commit_closed(ticket['token'],proof['total_bytes'],proof)
