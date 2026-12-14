"""Conservative, data-only admission arithmetic for a future Windows group.

This module starts no processes, acquires no leases, and authorizes no native
execution. The eventual coordinator must validate actual paths/runtime files,
hold native-worker.lock, apply Windows Jobs, and prove whole-group closure.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import PureWindowsPath
import re

GIB = 1024**3
MIB = 1024**2


def need(value, reason):
    if not value:
        raise ValueError(reason)


def integer(value, minimum, maximum, reason):
    need(type(value) is int and minimum <= value <= maximum, reason)
    return value


def windows_path(value):
    need(type(value) is str and value and not any(c in value for c in '\0*?'), 'group_path_text')
    path = PureWindowsPath(value)
    need(path.is_absolute() and re.fullmatch('[A-Za-z]:', path.drive) and
         all(p not in ('.', '..') and not p.endswith((' ', '.')) and ':' not in p
             for p in path.parts[1:]), 'group_path_absolute_local')
    need(value.replace('/', '\\') == str(path), 'group_path_noncanonical')
    return path


def overlap(left, right):
    return left == right or left.is_relative_to(right) or right.is_relative_to(left)


def validate_profile(profile):
    fields = {'kind', 'schema_version', 'maximum_workers', 'native_memory_bytes',
              'worker_tree_memory_bytes', 'coordinator_memory_bytes', 'minimum_free_memory_bytes',
              'minimum_free_disk_bytes', 'data_root', 'archive_id', 'volume_serial',
              'execution_enabled'}
    need(type(profile) is dict and set(profile) == fields and
         profile['kind'] == 'axone_windows_group_resource_profile' and
         type(profile['schema_version']) is int and profile['schema_version'] in (1,2) and
         profile['execution_enabled'] is False, 'group_profile_schema')
    integer(profile['maximum_workers'], 1, 3 if profile['schema_version']==1 else 10, 'group_maximum_workers')
    integer(profile['native_memory_bytes'], 32*MIB, 4*GIB, 'group_native_memory')
    integer(profile['worker_tree_memory_bytes'], profile['native_memory_bytes']+256*MIB,
            9*GIB//2, 'group_worker_tree_memory')
    integer(profile['coordinator_memory_bytes'], 256*MIB, GIB, 'group_coordinator_memory')
    integer(profile['minimum_free_memory_bytes'], 4*GIB, 64*GIB, 'group_free_memory_reserve')
    integer(profile['minimum_free_disk_bytes'], 32*GIB, 2**63-1, 'group_free_disk_reserve')
    root = windows_path(profile['data_root'])
    need(root.drive.upper() == 'E:' and len(root.parts) >= 2, 'group_data_root_drive')
    need(profile['archive_id'] == '7d37d9df-beda-4bdd-9cc2-7068e364f154' and
         profile['volume_serial'] == 'CC129017', 'group_archive_identity')
    return root


def plan_group(profile, observation, requests):
    """Select a prefix that fits *both* measured and declared free resources.

    Run only before starting a fresh group. Existing allocations cannot be
    refunded by this function: any unfinished group makes the request invalid.
    The registry's remaining disk quantity is independent of OS free space.
    """
    root = validate_profile(profile)
    fields = {'kind', 'schema_version', 'host', 'volume_serial', 'archive_id',
              'available_memory_bytes', 'total_memory_bytes', 'free_disk_bytes',
              'registry_available_disk_bytes', 'physical_cores', 'observed_utc',
              'unfinished_owned_groups'}
    if profile['schema_version']==2:fields.add('logical_processors')
    need(type(observation) is dict and set(observation) == fields and
         observation['kind'] == 'axone_windows_group_resource_observation' and
         type(observation['schema_version']) is int and observation['schema_version'] == profile['schema_version'],
         'group_observation_schema')
    need(type(observation['host']) is str and observation['host'].upper() == 'AQUA3060' and
         observation['volume_serial'] == profile['volume_serial'] and
         observation['archive_id'] == profile['archive_id'], 'group_observation_identity')
    for key in ('available_memory_bytes', 'total_memory_bytes', 'free_disk_bytes',
                'registry_available_disk_bytes'):
        integer(observation[key], 0, 2**63-1, 'group_observed_quantity:'+key)
    need(observation['available_memory_bytes'] <= observation['total_memory_bytes'], 'group_impossible_memory')
    cores = integer(observation['physical_cores'], 1, 1024, 'group_physical_cores')
    cpu_slots=cores
    if profile['schema_version']==2:
        cpu_slots=integer(observation['logical_processors'],cores,2048,'group_logical_processors')
    need(type(observation['observed_utc']) is str and
         re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z', observation['observed_utc']),
         'group_observation_time')
    need(type(observation['unfinished_owned_groups']) is int and
         observation['unfinished_owned_groups'] == 0, 'group_unfinished_owner_blocks_admission')
    need(type(requests) is list and 1 <= len(requests) <= 1000, 'group_requests')
    seen = set(); paths = []; sources = []; source_roots = set()
    for request in requests:
        need(type(request) is dict and set(request) == {'case_id', 'source_root_commit',
             'source_directory', 'runtime_directory', 'runtime_fingerprint', 'output_directory',
             'maximum_primary_bytes', 'maximum_log_bytes'}, 'group_request_schema')
        name = request['case_id']
        need(type(name) is str and re.fullmatch('[a-z][a-z0-9_]{1,159}', name) and
             name not in seen, 'group_duplicate_or_invalid_case')
        seen.add(name)
        for field, length in (('source_root_commit', 40), ('runtime_fingerprint', 64)):
            need(type(request[field]) is str and re.fullmatch('[0-9a-f]{'+str(length)+'}', request[field]),
                 'group_request_hash:'+field)
        source_roots.add(request['source_root_commit'])
        source = windows_path(request['source_directory'])
        sources.append(source)
        runtime = windows_path(request['runtime_directory'])
        output = windows_path(request['output_directory'])
        need(runtime.is_relative_to(root/'Runtime') and output.is_relative_to(root/'NativeChecks') and
             runtime != root/'Runtime' and output != root/'NativeChecks', 'group_private_directory_root')
        need(not any(overlap(a, b) for a, b in ((source, runtime), (source, output), (runtime, output))),
             'group_source_runtime_output_overlap')
        for previous in paths:
            need(not any(overlap(a, b) for a in (runtime, output) for b in previous),
                 'group_worker_directories_overlap')
        paths.append((runtime, output))
        integer(request['maximum_primary_bytes'], 1, 2**63-1, 'group_primary_limit')
        integer(request['maximum_log_bytes'], 1, 2**63-1, 'group_log_limit')
    need(len(source_roots) == 1, 'group_mixed_source_roots')
    need(not any(overlap(source, mutable) for source in sources for pair in paths for mutable in pair),
         'group_cross_worker_source_overlap')
    selected = []; memory = profile['coordinator_memory_bytes']
    disk = 0; reasons = []
    for request in requests:
        candidate_memory = memory+profile['worker_tree_memory_bytes']
        candidate_disk = disk+request['maximum_primary_bytes']+request['maximum_log_bytes']
        reasons = []
        if len(selected) >= min(profile['maximum_workers'], cpu_slots): reasons.append('worker_or_core_limit')
        if candidate_memory+profile['minimum_free_memory_bytes'] > observation['available_memory_bytes']:
            reasons.append('measured_available_memory')
        if candidate_disk+profile['minimum_free_disk_bytes'] > observation['free_disk_bytes']:
            reasons.append('measured_free_disk')
        if candidate_disk > observation['registry_available_disk_bytes']:
            reasons.append('declared_remaining_disk_quantity')
        if reasons:
            break
        selected.append(deepcopy(request)); memory = candidate_memory; disk = candidate_disk
    return {'kind': 'axone_windows_group_resource_plan', 'schema_version': 1,
        'execution_authorized': False, 'processes_started': 0, 'resources_reserved': False,
        'actual_path_aliases_checked': False, 'kernel_job_limits_checked': False,
        'profile': deepcopy(profile), 'observation': deepcopy(observation),
        'selected': selected, 'deferred_case_ids': [r['case_id'] for r in requests[len(selected):]],
        'first_deferred_reasons': reasons, 'worker_count': len(selected),
        'whole_group_memory_limit_bytes': memory if selected else 0,
        'new_output_quantity_bytes': disk,
        'required_available_memory_bytes': memory+profile['minimum_free_memory_bytes'] if selected else 0,
        'required_free_disk_bytes': disk+profile['minimum_free_disk_bytes'] if selected else 0,
        'pending_before_execution': ['fresh_resource_readback', 'atomic_quantity_reservation',
            'native_worker_lock_owned_by_coordinator', 'actual_private_path_and_runtime_audit',
            'windows_whole_group_and_worker_limits', 'owned_job_identity_and_closure',
            'isolated_parallel_raw_trace_parity']}
