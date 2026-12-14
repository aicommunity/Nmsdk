"""Complete P7 group declarations and prospective budgets; never admission."""
from copy import deepcopy
import json

GIB = 1024**3
MIB = 1024**2
MAXIMUM_WORKERS = 10
META = 128*MIB
PROFILE = 'P7-ten-worker-prospective-budgets-v1'


def need(value, reason):
    if not value:
        raise ValueError('P7_groups_'+reason)


def profile():
    return {'id': PROFILE, 'maximum_workers': MAXIMUM_WORKERS,
            'native_memory_bytes': GIB, 'worker_tree_memory_bytes': 2*GIB,
            'coordinator_memory_bytes': GIB//2, 'minimum_free_memory_bytes': 4*GIB,
            'reader_memory_bytes': 2*GIB, 'reader_parallelism': 1,
            'minimum_free_disk_bytes': 64*GIB, 'native_wall_seconds': 86400,
            'worker_wall_seconds': 86700, 'is_measured_profile': False,
            'execution_authorized': False}


def declaration_files(load, selected=None):
    import robustness_native_contract as native
    import robustness_runtime_projection as runtime
    b = runtime.b
    index, shards, _ = selected or native.selectors(load)
    if index['scope'] == b.ENGINEERING:
        return {}
    need(index['scope'] == b.FULL and index['model_count'] == 310 and index['task_count'] == 16740,
         'full_scientific_inventory')
    published_path = b.BASE+'group-plan-source-v1/profile.json'
    published_raw = load(published_path);published = json.loads(published_raw)
    need(published.get('kind') == 'axone_robustness_group_source_profile' and
         type(published.get('schema_version')) is int and published['schema_version'] == 1 and
         published.get('runtime_execution_allowed') is False and published.get('profile') == profile(), 'published_profile')
    tasks = [];universe = b.expected_parents()
    for number, shard in enumerate(shards):
        protocol_path = runtime.PROTOCOLS+f'shard{number:03d}.json'
        protocol_raw = load(protocol_path)
        recipe = json.loads(protocol_raw)
        native.declared_tests(recipe)
        need(recipe['scope'] == b.FULL and recipe['shard_index'] == number and
             recipe['bound_condition_ids'] == [row['id'] for row in shard['tasks']], 'shard_recipe_inventory')
        recipe_ref = b.record(protocol_path, protocol_raw)
        for task in shard['tasks']:
            ref = task['record'];raw = load(ref['workspace_path'])
            need(b.record(ref['workspace_path'], raw) == ref, 'condition_bytes')
            condition = json.loads(raw)
            need(condition['id'] == task['id'] and condition['model_id'] in universe, 'condition_identity')
            runtime.configuration_valid(condition)
            original = load(condition['source_condition_record']['workspace_path'])
            need(b.record(condition['source_condition_record']['workspace_path'], original) == condition['source_condition_record']
                 and original == b.encode(runtime.original_condition(condition)), 'scientific_source_copy')
            tasks.append({'case_id': task['id'], 'condition_record': deepcopy(ref),
                          'protocol_record': deepcopy(recipe_ref),
                          'execution_limits': deepcopy(condition['execution_limits'])})
    ids = [row['case_id'] for row in tasks]
    need(ids == sorted(set(ids)) and len(ids) == 16740, 'complete_unique_task_inventory')
    files = {};groups = [];base = b.BASE+'window-group-plan-v1/'
    def put(path, value):
        raw = b.encode(value)
        need(len(raw) <= 1024**2, 'published_file_size')
        files[path] = raw
        return b.record(path, raw)
    for offset in range(0, len(tasks), MAXIMUM_WORKERS):
        ordinal = offset//MAXIMUM_WORKERS
        group = {'kind': 'axone_robustness_native_group_declaration', 'schema_version': 1,
                 'runtime_execution_allowed': False, 'id': f'group{ordinal:04d}',
                 'ordinal': ordinal, 'resource_profile': PROFILE,
                 'tasks': tasks[offset:offset+MAXIMUM_WORKERS],
                 'parent_and_control_admission_complete': False}
        groups.append(put(base+f'groups/group{ordinal:04d}.json', group))
    put(base+'index.json', {'kind': 'axone_robustness_native_group_plan_index', 'schema_version': 1,
        'runtime_execution_allowed': False, 'scope': b.FULL, 'model_count': 310,
        'source_task_count': len(tasks), 'source_index_record': b.record(b.OUTPUT+'index.json', load(b.OUTPUT+'index.json')),
        'group_count': len(groups), 'groups': groups, 'profile': profile(),
        'profile_record': b.record(published_path, published_raw),
        'reused_primary_requires_verified_sealed_native_and_reader': True,
        'scientific_matrix_complete': False, 'resources_reserved': False})
    return files


def pending(group, completed_case_ids=()):
    """Pure queue selection; caller still must verify every requested reuse."""
    need(group.get('kind') == 'axone_robustness_native_group_declaration' and
         type(group.get('schema_version')) is int and group['schema_version'] == 1 and
         group.get('runtime_execution_allowed') is False and group.get('resource_profile') == PROFILE and
         type(group.get('ordinal')) is int and 0 <= group['ordinal'] < 1674 and
         group.get('id') == f"group{group['ordinal']:04d}", 'group_schema')
    tasks = group.get('tasks')
    need(type(tasks) is list and len(tasks) == MAXIMUM_WORKERS, 'whole_declared_group')
    ids = [row['case_id'] for row in tasks]
    need(ids == sorted(set(ids)), 'unique_sorted_group_members')
    completed = list(completed_case_ids)
    need(all(type(case) is str for case in completed) and len(completed) == len(set(completed)) and
         set(completed) <= set(ids), 'reused_case_inventory')
    return {'kind': 'axone_robustness_pending_group_selection', 'schema_version': 1,
            'runtime_execution_allowed': False, 'declared_group_id': group['id'],
            'declared_tasks': deepcopy(tasks), 'pending_tasks': deepcopy([row for row in tasks if row['case_id'] not in completed]),
            'reuse_requested_case_ids': [case for case in ids if case in completed],
            'reuse_evidence_verified': False, 'primary_claims_acquired': False}


def budget(selection, runtime_copy_bytes):
    """Plan the whole remaining group; capacity/OS/Job readback remains required."""
    need(selection.get('kind') == 'axone_robustness_pending_group_selection' and
         type(selection.get('schema_version')) is int and selection['schema_version'] == 1 and
         selection.get('runtime_execution_allowed') is False, 'pending_selection_schema')
    need(type(runtime_copy_bytes) is int and 1 <= runtime_copy_bytes <= 16*GIB, 'runtime_copy_bytes')
    tasks = selection['pending_tasks'];declared = selection['declared_tasks'];reuse = selection['reuse_requested_case_ids']
    ids = [row['case_id'] for row in declared]
    need(len(ids) == MAXIMUM_WORKERS and ids == sorted(set(ids)) and len(reuse) == len(set(reuse)) and
         set(reuse) <= set(ids) and tasks == [row for row in declared if row['case_id'] not in reuse],
         'selection_preserves_every_unreused_member')
    from robustness_runtime_projection import limits
    need(all(row.get('execution_limits') == limits() for row in declared), 'explicit_native_resource_profile')
    count = len(tasks);p = profile()
    native = count*(8*GIB+GIB)
    readers = count*META
    metadata = META if count else 0
    runtimes = count*runtime_copy_bytes
    memory = p['coordinator_memory_bytes']+count*p['worker_tree_memory_bytes'] if count else 0
    return {'kind': 'axone_robustness_group_prospective_budget', 'schema_version': 1,
            'runtime_execution_allowed': False, 'profile': PROFILE, 'workers': count,
            'native_quantity_bytes': native, 'reader_quantity_bytes': readers,
            'group_metadata_quantity_bytes': metadata, 'retained_runtime_quantity_bytes': runtimes,
            'total_new_quantity_bytes': native+readers+metadata+runtimes,
            'whole_group_memory_bytes': memory,
            'required_available_memory_bytes': memory+p['minimum_free_memory_bytes'] if count else 0,
            'required_free_disk_bytes': native+readers+metadata+runtimes+p['minimum_free_disk_bytes'] if count else 0,
            'logical_processors_required': count, 'is_measured_cost': False,
            'capacity_reserved': False, 'OS_resources_observed': False, 'native_group_admitted': False}
