"""Verify transported input bytes before invoking the unchanged full P6 reader."""
import base64,json
from pathlib import Path
import peer_main_evaluation as p
import qualified_axone_runtime as q

def audit(folder,contract,compiled_source,group_result):
    from Scripts.StructTrain.AxoneTimeLearner import native_input_bundle as packed
    result=q.read(folder/'result.json');runtime=q.read(folder/'runtime.json');job=q.read(folder/'native-gate/process/result.json')
    p.need(result['kind']=='axone_server15_native_gate'and result['complete']is True and result['native_checks_passed']is True and
        result['compiled_root_commit']==p.ROOT and result['execution_node']==contract['execution_node']and result['execution_profile']==p.PROFILE and
        result['selected_test_id']==contract['expected_test_ids'][0]and result['frozen_generic_supervisor_executed']is False and
        result['training_repeated']is False and result['original_g00_repeated']is False,'transport_real_native_scope')
    p.need(runtime['runtime_fingerprint']==contract['runtime_fingerprint']and runtime['source_closure']['root']['head']==p.ROOT and
        runtime['execution_node']==contract['execution_node']and job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and
        job['all_processes_closed']is True and job['descendants_terminated']is False and job['runtime_provenance']=='loaded_files_captured'and
        job['cooperative_capture']=='completed','transport_captured_closed_execution')
    p.need(group_result['all_owned_worker_jobs_closed']is True and group_result['execution_node']==contract['execution_node'],'transport_outer_group_closed')
    bundle=folder/'peer-inputs.bundle.json';verification=packed.verify(bundle,verify_originals=False)
    before=q.read(folder/'input-bundle-before.json');after=q.read(folder/'input-bundle-after.json')
    p.need(before==after==dict(verification,original_sources_rechecked=True),'transport_full_input_integrity')
    spec=q.read(folder/'gate-specification.json');declarations=spec['data_inputs'];p.need(len(declarations)==1,'transport_single_exact_package')
    declaration=declarations[0];origin=Path(group_result['local_staging_root'])/'NativeChecks'/contract['attempt_id']
    p.need(declaration==dict(name='exact_input_bundle',path=str(origin/'peer-inputs.bundle.json'),**q.record(bundle))and
        spec['maximum_wall_seconds']==contract['execution_limits']['maximum_wall_seconds']and
        spec['process_limits']==dict(memory_bytes=contract['execution_limits']['maximum_memory_bytes'],maximum_processes=8),'transport_origin_path_and_limits')
    captured=q.read(folder/'native-gate/data-inputs-after.json');roles=captured.get('descriptor',{}).get('roles')
    p.need(captured['source_bytes_unchanged']is True and captured['staged_bytes_unchanged']is True and set(roles)=={'input0'},'transport_actual_backend_staging')
    p.need(roles['input0']['source_path']==declaration['path']and roles['input0']['staged_name']=='exact_input_bundle'and
        all(roles['input0'][k]==declaration[k]for k in('bytes','sha256'))and
        q.record(folder/'native-gate/native-inputs/exact_input_bundle')==q.record(bundle),'transport_exact_staged_copy')
    own=q.read(folder/'auxiliary-execution-producer.json')
    p.need(own['producer_root_commit']==contract['producer_root_commit']and own['source_records']==contract['producer_records']and
        own['scientific_cpp_changed']is False and own['original_g00_repeated']is False,'transport_actual_auxiliary_producer')
    p.need(q.read(folder/'peer-dispatch-contract.json')==contract,'transport_dispatch_contract')
    p.publication_valid(q.read(folder/'peer-bin-publication.json'),q.read(folder/'peer-group-contract.json'),q.record(folder/'peer-group-contract.json'))
    recipe=q.read(folder/'source-protocol.json');admission=q.read(compiled_source/(p.BASE+'protocols/P6-main-peer-host-admission-v1.json'))
    p.need(recipe['source_records']==admission['source_records']and recipe['kind']=='axone_main_evaluation_contract'and
        recipe['protocol_id']=='P6-main-axone-evaluation-v3'and recipe['condition_bytes_unchanged']is True,'transport_real_compiled_record_set')
    before_group=q.read(folder/'native-group-admission-before.json');after_group=q.read(folder/'native-group-admission-after.json')
    p.need(before_group==after_group and before_group['case_id']==contract['case_id']and before_group['scientific_execution_authorized']is True and
        before_group['new_training_authorized']is False and before_group['original_g00_retry_authorized']is False and
        before_group['caller_kernel_job_membership_verified']is True and before_group['coordinator_lock_observed_held']is True,'transport_live_owner_binding')
    p.need(len(group_result['group_result']['workers'])==10 and before_group['group_id']==group_result['group_result']['group_id']and
        group_result['group_result']['workers'][contract['case_id']]['all_processes_closed']is True,'transport_same_outer_slot')
    original=q.read(folder/'main-condition.json');p.need(p.reference_record((folder/'main-condition.json').read_bytes(),contract['condition_record']['workspace_path'])==contract['condition_record'],
        'transport_unchanged_original_config')
    values={m['declaration']['name']:m for m in q.read(bundle)['members']}
    aliases=q.read(folder/'source-input-paths.json');p.need(aliases['input_bytes_modified']is False and
        aliases['literal_cpp_archive_root']==r'E:\Nmsdk-AxoneTimeLearner-Data'and len(aliases['rows'])==len(original['external_data_inputs']),'transport_explicit_share_aliases')
    # Scientific E: paths may be captured as their canonical UNC aliases on a
    # peer. Recheck bytes on the authority, never pretend path strings match.
    for row,alias in zip(original['external_data_inputs'],aliases['rows']):
        p.need(alias['name']==row['name']and alias['declared_path']==row['path']and
            all(alias[k]==row[k]for k in('bytes','sha256')),'transport_original_input_alias')
        actual=values[row['name']];d=actual['declaration']
        p.need(d['path']==alias['captured_path']and all(d[k]==row[k]for k in('bytes','sha256'))and
            q.record(row['path'])=={k:row[k]for k in('bytes','sha256')}and
            base64.b64decode(actual['base64'])==Path(row['path']).read_bytes(),'transport_each_original_input_byte')
    return dict(kind='axone_peer_main_transport_audit',complete=True,models_executed=False,case_id=contract['case_id'],
        execution_node=contract['execution_node'],packed_input_members=verification['members'],every_original_input_rechecked=True,
        actual_loaded_runtime_verified=True,old_frozen_scientific_reader_still_required=True,original_g00_failure_preserved=True)
