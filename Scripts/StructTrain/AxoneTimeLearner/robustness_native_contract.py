"""Bounded P7 Native recipes and real frozen-parent admission.

Recipe generation is pure source preparation. It does not admit a runtime,
resource profile, parallel group, scientific result or synthetic P6 parent.
"""
import json
import re
from pathlib import Path, PureWindowsPath
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import main_evaluation_lineage as h
from bind_robustness_batches import BASE, OUTPUT, FULL, ENGINEERING, DATA, expected_parents, record
from robustness_batch_reader import declaration

KIND = 'axone_robustness_window_batch_contract'
PROTOCOL = 'P7-robustness-window-batches-v1'
PREFIX = 'P7Windows/AxoneRobustnessWindowBatch.ExecutesEveryWholeDeclaredConditionOnItsFrozenParent/'
OWN = [h.SCRIPTS+name for name in (
    'robustness_native_contract.py', 'bind_robustness_batches.py', 'robustness_batch_reader.py',
    'robustness_parent_corpus.py',
    'accounted_parent_catalog.py', 'accounted_parent_collection.py',
    'bound_p7_authoring.py', 'accounted_parent_publication.py',
    'accounted_compute_handoff.py',
    'peer_main_evaluation.py', 'peer_main_queue.py', 'peer_main_pipeline_queue.py', 'peer_main_technical_closure.py',
    'retained_p7_parent.py',
    'retained_postcal_p7_parent.py', 'retained_postcal_import.py', 'retained_postcal_state.py', 'retained_postcal_parent.py',
    'robustness_runtime_projection.py',
    'run_robustness_engineering_pipeline.py', 'robustness_compute_guard.py', 'robustness_primary_claim.py',
    'p4_completed_handoff.py', 'main_group_matrix_publication.py', 'run_main_matrix_batch.py',
    'main_evaluation_completed.py', 'Seal-Server15CompletedMainEvaluation.py',
    'distributed_main_completion.py', 'technical_queue_provenance.py', 'Read-Server15DistributedMainCompletion.py',
    'main_evaluation_matrix.py', 'main_evaluation_group_state.py', 'run_main_evaluation_pipeline.py',
    'main_native_group_state.py', 'main_canonical_phase.py', 'run_main_matrix_case.py', 'main_group_admission.py',
    'robustness_group_plan.py',
    'robustness_group_admission.py', 'robustness_archived_group.py', 'native_group_admission.py', 'windows_group_reservation.py',
    'run_robustness_native_group.py',
      'robustness_group_resume.py', 'run_robustness_group_matrix.py',
    'windows_group_coordinator.py', 'windows_owned_worker.py',
    'robustness_window_control.py', 'Analyze-Server15RobustnessWindowControl.py',
    'run_robustness_control_slot.py', 'run_robustness_control_controller.py',
    'robustness_control_aggregate.py', 'Analyze-Server15RobustnessControlAggregate.py', 'run_robustness_control_aggregate.py',
    'robustness_window_reader.py', 'robustness_execution_plan.py', 'robustness_batches.py',
    'Analyze-Server15RobustnessBatch.py', 'Analyze-Server15CanonicalStudy.py',
    'Analyze-Server15LongStreamReadout.py', 'Run-Server15NativeGate.py',
    'Seal-Server15Attempt.py', 'main_evaluation_lineage.py', 'main_retained_training_parent.py', 'all_span_local_evaluation.py',
    'main_execution_budget.py', 'native_input_bundle.py')]
OWN += ['Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp',
        'Tests/Integration/Support/AxoneRobustnessWindow.inc',
        'Tests/Integration/Support/AxoneRobustnessWindowPlan.h',
        'Tests/Integration/Support/AxoneRetainedP7ParentPlan.h',
        'Tests/Integration/Support/AxoneAccountedParentReference.h',
        'Tests/Integration/Support/AxoneAccountedParentCatalogPlan.h',
        'Tests/Integration/Support/AxoneRetainedPostCalImportPlan.h',
        'Tests/Integration/Support/AxoneRetainedPostCalP7ParentPlan.h',
        'Tests/Integration/Support/AxoneStudyArtifacts.h']
OWN += [BASE+'engineering-pipeline-source-v1/compute-predecessor.json']
OWN += [BASE+'group-plan-source-v1/profile.json']
OWN += [h.BASE+f'P6/main-inputs-v1/span{span}_f20000.json' for span in (25,50,100,200,480)]
OWN += [h.BASE+'P6/main-matrix-26x10-v1/plan.json']


def need(value, reason):
    if not value:
        raise ValueError('P7_native_'+reason)


def identifier(value):
    need(type(value) is str and re.fullmatch('[A-Za-z0-9_]{1,160}', value), 'case_identifier')
    return value


def canonical_record(name, raw):
    raw = raw.replace(b'\r\n', b'\n')
    return {'workspace_path': name, 'canonical_lf_bytes': len(raw), 'canonical_lf_sha256': h.sha(raw)}


def selectors(load):
    index_name = OUTPUT+'index.json'
    index_raw = load(index_name)
    need(b'\r' not in index_raw, 'index_exact_LF')
    index = json.loads(index_raw)
    need(index.get('kind') == 'axone_robustness_runtime_index' and
         type(index.get('schema_version')) is int and index['schema_version'] == 1 and
         index.get('runtime_execution_allowed') is True and index.get('scope') in (FULL, ENGINEERING), 'bound_index')
    if 'accounted_parent_catalog' in index:
        from accounted_parent_catalog import reference_contract
        reference_contract(index['accounted_parent_catalog'])
    refs = {index_name: canonical_record(index_name, index_raw)}
    shards, tasks = [], []
    need(type(index.get('shards')) is list and index['shards'], 'nonempty_shards')
    for ref in index['shards']:
        name = ref['workspace_path']
        need(name.startswith(OUTPUT+'shards/') and name not in refs, 'shard_path_or_duplicate')
        raw = load(name)
        need(b'\r' not in raw and record(name, raw) == ref, 'shard_bytes')
        refs[name] = canonical_record(name, raw)
        shard = json.loads(raw)
        need(shard.get('kind') == 'axone_robustness_runtime_task_shard' and
             type(shard.get('schema_version')) is int and shard['schema_version'] == 1 and
             type(shard.get('tasks')) is list and 0 < len(shard['tasks']) <= 256, 'bounded_shard')
        for task in shard['tasks']:
            case = identifier(task['id'])
            need(task['record']['workspace_path'] == OUTPUT+'conditions/'+case+'.json', 'task_path')
        shards.append(shard)
        tasks.extend(shard['tasks'])
    ids = [task['id'] for task in tasks]
    need(ids == sorted(set(ids)), 'unique_sorted_tasks')
    universe = expected_parents()
    models = {case.rsplit('__', 1)[0] for case in ids}
    need(models <= set(universe), 'known_models')
    if index['scope'] == FULL:
        need(models == set(universe) and len(shards) == 66, 'full_310_parent_inventory')
    else:
        need(len(models) == 1 and len(shards) == 1, 'one_engineering_parent')
    need(set(ids) == {name+f'__batch{i:03d}' for name in models for i in range(54)} and
         type(index.get('model_count')) is int and index['model_count'] == len(models) and
         type(index.get('task_count')) is int and index['task_count'] == len(ids), 'all_54_batches_of_each_parent')
    return index, shards, refs


def recipe(load, shared_records, shard_index, selected=None):
    """Produce one bounded source recipe; no evidence or model execution."""
    index, shards, refs = selected or selectors(load)
    refs = dict(refs)
    need(type(shard_index) is int and 0 <= shard_index < len(shards), 'shard_index')
    need(type(shared_records) is list and len({r['workspace_path'] for r in shared_records}) == len(shared_records)
         and {r['workspace_path'] for r in shared_records} == set(OWN), 'exact_code_dependency_inventory')
    refs.update({r['workspace_path']: r for r in shared_records})
    documents = {}

    def declared(ref):
        name = ref['workspace_path']
        need(type(name) is str and name.startswith(BASE) and '..' not in name.split('/') and '\\' not in name, 'source_member_path')
        if name in documents:
            previous, value = documents[name]
            need(previous == ref, 'inconsistent_source_reference')
            return value
        raw = load(name)
        need(b'\r' not in raw and record(name, raw) == ref, 'source_member_bytes')
        value = canonical_record(name, raw)
        need(name not in refs or refs[name] == value, 'inconsistent_source_record')
        refs[name] = value
        value = json.loads(raw)
        documents[name] = (dict(ref), value)
        return value

    ids = []
    for task in shards[shard_index]['tasks']:
        condition = declared(task['record'])
        need(condition.get('kind') == 'axone_robustness_window_batch_configuration' and
             condition.get('runtime_execution_allowed') is True and condition.get('id') == task['id'], 'bound_task')
        need(condition.get('accounted_parent_catalog') == index.get('accounted_parent_catalog') and
             ('accounted_parent_catalog' in condition) == ('accounted_parent_catalog' in index),'same_catalogue_in_every_task')
        for key in ('parent_binding_record', 'plan_record', 'batch_source_record', 'corpus_record'):
            declared(condition[key])
        if 'source_condition_record' in condition:
            declared(condition['source_condition_record'])
        ids.append(task['id'])
    value = {'kind': KIND, 'schema_version': 1, 'protocol_id': PROTOCOL,
            'runtime_execution_allowed': True, 'scope': index['scope'],
            'shard_index': shard_index, 'shard_count': len(shards), 'model_count': index['model_count'],
            'total_task_count': index['task_count'], 'bound_condition_ids': ids,
            'expected_test_ids': [PREFIX+case for case in ids],
            'source_records': [refs[name] for name in sorted(refs)],
            'recipe_is_not_resource_or_parallel_admission': True}
    if 'accounted_parent_catalog' in index:value['accounted_parent_catalog'] = index['accounted_parent_catalog']
    return value


def declared_tests(value, partition='all'):
    need(type(value) is dict and value.get('kind') == KIND and
         type(value.get('schema_version')) is int and value['schema_version'] == 1 and
         value.get('protocol_id') == PROTOCOL and value.get('runtime_execution_allowed') is True and
         value.get('scope') in (FULL, ENGINEERING) and partition == 'all', 'recipe_scope')
    if 'accounted_parent_catalog' in value:
        from accounted_parent_catalog import reference_contract
        reference_contract(value['accounted_parent_catalog'])
    ids = value.get('bound_condition_ids')
    need(type(ids) is list and 0 < len(ids) <= 256 and all(identifier(case) for case in ids) and
         ids == sorted(set(ids)) and value.get('expected_test_ids') == [PREFIX+case for case in ids], 'one_bounded_partition')
    full = value['scope'] == FULL
    need(type(value.get('shard_index')) is int and 0 <= value['shard_index'] < (66 if full else 1) and
         type(value.get('shard_count')) is int and value['shard_count'] == (66 if full else 1) and
         type(value.get('model_count')) is int and value['model_count'] == (310 if full else 1) and
         type(value.get('total_task_count')) is int and value['total_task_count'] == (16740 if full else 54), 'declared_total_scope')
    refs = value.get('source_records')
    need(type(refs) is list and len({r['workspace_path'] for r in refs}) == len(refs) and
         set(OWN) <= {r['workspace_path'] for r in refs}, 'declared_dependencies')
    for ref in refs:
        need(type(ref['canonical_lf_bytes']) is int and 0 < ref['canonical_lf_bytes'] <= 1024**2 and
             type(ref['canonical_lf_sha256']) is str and re.fullmatch('[0-9a-f]{64}', ref['canonical_lf_sha256']), 'source_record_type')
    return value['expected_test_ids']


def condition_valid(value, condition, selected):
    declared_tests(value)
    need(type(condition) is dict and condition.get('kind') == 'axone_robustness_window_batch_configuration' and
         type(condition.get('schema_version')) is int and condition['schema_version'] == 1 and
         condition.get('runtime_execution_allowed') is True and condition.get('id') in value['bound_condition_ids'] and
         selected == PREFIX+condition['id'] and condition.get('archive_id') == h.ARCHIVE and
         condition.get('data_root') == DATA, 'guarded_condition_selection')
    need(condition.get('accounted_parent_catalog') == value.get('accounted_parent_catalog') and
         ('accounted_parent_catalog' in condition) == ('accounted_parent_catalog' in value),'same_runtime_catalogue')
    from robustness_runtime_projection import configuration_valid
    configuration_valid(condition)


def execution_scope(value, group_ticket):
    need(value.get('scope') == ENGINEERING or group_ticket is not None, 'full_matrix_requires_owned_native_group')
    if group_ticket is not None:
        # This only selects the verifier. NativeGate still checks real control,
        # source, capacity, claim, registration and caller kernel Job membership.
        need(value.get('scope') == FULL and isinstance(group_ticket, (str, Path)), 'parallel_group_not_yet_admitted')
        ticket = h.read(Path(group_ticket))
        need(ticket.get('kind') == 'axone_native_group_slot_ticket' and type(ticket.get('schema_version')) is int and
             ticket['schema_version'] == 2 and ticket.get('execution_scope') == 'P7_whole_window_batches_ten_workers_v1' and
             type(ticket.get('scientific_binding')) is dict, 'scientific_group_verifier_route')


def merge_external_inputs(existing, added):
    """Retain one declaration per exact Windows path, without aliasing bytes."""
    result, paths, names = [], {}, {}
    for row in [*existing, *added]:
        path = str(PureWindowsPath(row['path'])).casefold()
        name = row['name'].casefold()
        need(name not in names or names[name] == path, 'external_input_name_collision')
        if path in paths:
            need(all(paths[path][key] == row[key] for key in ('bytes', 'sha256')), 'external_input_changed')
        else:
            result.append(row)
            paths[path] = row
        names[name] = path
    return result


def completed_main_inputs(scope, accounted_reference=None, data=None, seal=None):
    """Use explicit accounted310 evidence or retain the strict legacy full260 guard."""
    if accounted_reference is not None:
        import accounted_parent_catalog as accounted
        from retained_p7_parent import input_adapter
        need(data is not None and seal is not None,'accounted_handoff_context')
        result=accounted.handoff(data,accounted_reference,seal,input_adapter())
        proof=accounted.archive_pointer(data,accounted_reference['pointer'],seal,'analysis',full=False)
        paths={'P7_accounted_catalogue_pointer':h.member(data,accounted_reference['pointer']['archive_relative']),
               'P7_accounted_catalogue_manifest':h.member(data,proof['manifest_relative']),
               'P7_accounted_catalogue_result':h.member(data,proof['attempt_relative'])/'result.json'}
        for key,ref in result['control_records'].items():paths['P7_accounted_control_'+key]=Path(ref['path'])
        for i,ref in enumerate(result.get('finalizer_records',[])):paths['P7_accounted_finalizer_'+str(i)]=Path(ref['path'])
        return paths
    if scope == ENGINEERING:return {}
    need(scope == FULL, 'completed_main_scope')
    import distributed_main_completion as completed
    queue, _, controls = completed.prerequisites()
    paths = {'P7_main_control_'+str(i):path for i,path in enumerate(controls)}
    for i,ref in enumerate(completed.authority_evidence(queue)):
        paths['P7_main_authority_evidence_'+str(i)] = Path(ref['path'])
    return paths


def recheck(source, data, value, condition, selected, seal):
    """Resolve actual sealed P6 data before/after Native, without simulations."""
    condition_valid(value, condition, selected)
    from robustness_runtime_projection import source_condition, source_provenance
    source_condition(source, condition)
    origin = source_provenance(source, condition)

    def load(name):
        return h.member(source, name).read_bytes()

    shared = [canonical_record(name, load(name)) for name in OWN]
    need(recipe(load, shared, value['shard_index']) == value, 'published_recipe_changed')
    reader = h.load('P7_native_parent_reader', source/(h.SCRIPTS+'Analyze-Server15RobustnessBatch.py'))
    codec = h.load('P7_native_parent_codec', source/(h.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
    name = OUTPUT+'conditions/'+condition['id']+'.json'
    need(json.loads(load(name)) == condition, 'selected_configuration_changed')
    binding, plan, partition, corpus = [json.loads(load(condition[key]['workspace_path'])) for key in
        ('parent_binding_record', 'plan_record', 'batch_source_record', 'corpus_record')]
    locked, _, parents = reader.parent(data, binding, corpus, seal, codec)
    groups = declaration(condition, binding, plan, partition, corpus, locked)
    paths = {'archive_marker': data/'archive.root.json', **completed_main_inputs(value['scope'],value.get('accounted_parent_catalog'),data,seal)}
    if 'source_corpus_path' in parents:paths['P7_parent_published_source_corpus'] = parents['source_corpus_path']
    for key,path in parents.get('additional_external_inputs',{}).items():paths['P7_retained_'+key] = path
    for kind in ('native', 'analysis'):
        paths['P7_parent_'+kind+'_pointer'] = parents[kind+'_pointer']
        paths['P7_parent_'+kind+'_manifest'] = h.member(data, parents[kind]['manifest_relative'])
    for key in ('evaluation_archive', 'pre_test_lock', 'evaluation_native_study', 'evaluation_corpus', 'evaluation_analysis_result'):
        paths['P7_parent_'+key] = h.member(data, binding[key]['data_relative_path'])
    external = [{'name': name, 'path': str(path), 'bytes': path.stat().st_size, 'sha256': h.sha(path.read_bytes())}
                for name, path in sorted(paths.items())]
    return {'kind': 'axone_robustness_native_parent_admission', 'schema_version': 1,
            'model_id': binding['model_id'], 'batch_id': condition['batch_id'],
            'groups': len(groups), 'windows': condition['root_windows'], 'samples': condition['samples'],
            'P6_native_manifest_sha256': parents['native']['manifest']['sha256'],
            'P6_analysis_manifest_sha256': parents['analysis']['manifest']['sha256'],
            'classifier_accepted_before_test': locked['classifier_accepted_before_test'],
            'diagnostic_evaluation': locked['diagnostic_evaluation'], 'external_data_inputs': external,
            'binding_source_git_provenance': origin,
            'models_executed': False, 'parallel_group_admitted': False}
