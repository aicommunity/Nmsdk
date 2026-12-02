"""Read-only admission to the explicit P6/P4 handoff for a P7 engineering run."""
import json
from pathlib import Path
import subprocess

import main_evaluation_lineage as h

CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
BUILD_NAMES = {'ninja.exe', 'cmake.exe', 'cl.exe', 'link.exe', 'msbuild.exe'}
MODEL_NAMES = {'neuromodelerconsole.exe', 'neuromodeler.exe', 'test_pulselib_storagecomponents.exe'}


def need(value, reason):
    if not value:
        raise ValueError('P7_compute_'+reason)


def process_inventory():
    script = r"""$ErrorActionPreference='Stop';[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$rows=@(Get-CimInstance Win32_Process|ForEach-Object {
 $created=$null;if($_.CreationDate){$created=$_.CreationDate.ToUniversalTime().ToString('o')}
 @{pid=[int]$_.ProcessId;name=$_.Name;creation_utc=$created}
});ConvertTo-Json -InputObject $rows -Compress -Depth 3
"""
    result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script],
                            capture_output=True, timeout=30)
    need(result.returncode == 0, 'CIM_inventory_failed')
    rows = json.loads(result.stdout.decode('utf-8-sig'))
    need(type(rows) is list and rows and len({row['pid'] for row in rows}) == len(rows) and
         all(type(row['pid']) is int and row['pid'] >= 0 and type(row['name']) is str and row['name']
             and (row['creation_utc'] is None or type(row['creation_utc']) is str) for row in rows), 'actual_nonempty_inventory')
    return rows


def blockers(rows):
    return [row for row in rows if row['name'].lower() in BUILD_NAMES|MODEL_NAMES or
            row['name'].lower().startswith('test_pulselib_')]


def require_idle(rows):
    need(type(rows) is list and rows, 'actual_nonempty_inventory')
    found = blockers(rows)
    need(not found, 'active_model_or_build')


def owned_instance(rows, launch):
    return any(row['pid'] == launch['process_id'] and row['creation_utc'] == launch['process_creation_utc'] for row in rows)


def matrix_valid(value, root):
    expected = {f'span{s}_{initial}_{rule}' for s in (25,50,100,200,480) for initial in ('uniform','hetero')
                for rule in ('managed','teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')}
    need(value.get('kind') == 'axone_local_evaluation_group_matrix_dispatch' and value.get('root_commit') == root and
         value.get('analysis_complete') is True and value.get('evaluation_matrix_complete') is True and
         type(value.get('cases')) is list and len(value['cases']) == 50 and
         {row['case_id'] for row in value['cases']} == expected and type(value.get('native_groups')) is list and
         len(value['native_groups']) == 5 and {row['span_ms'] for row in value['native_groups']} == {25,50,100,200,480},
         'complete_fifty_case_matrix')


def p4_barrier(state, progress, launch, rows, publication_exists, request_exists):
    need(not publication_exists, 'P4_publication_already_present')
    if owned_instance(rows, launch):
        need(state.get('finished') is False and progress.get('phase') == 'waiting_for_publication' and request_exists,
             'P4_not_at_publication_barrier')
        return 'live_publication_wait'
    need(state.get('finished') is True and state.get('complete') is False and
         state.get('training_matrix_complete') is False, 'P4_owner_missing_without_unused_terminal_state')
    return 'closed_before_full_training'


def read_control(name, expected_root, launch_sha):
    need(type(name) is str and name and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in name), 'control_namespace')
    folder = h.member(CONTROL, name)
    raw = (folder/'launch.json').read_bytes()
    need(h.sha(raw) == launch_sha, 'launch_changed')
    launch, state = json.loads(raw), h.read(folder/'state.json')
    need(launch.get('root_commit') == state.get('root_commit') == expected_root and
         launch.get('process_id') == state.get('process_id') and type(launch.get('process_id')) is int and
         type(launch.get('process_creation_utc')) is str, 'control_owner_binding')
    return folder, launch, state


def ready(data, specification, seal):
    need(specification.get('kind') == 'axone_robustness_engineering_handoff_contract' and
         type(specification.get('schema_version')) is int and specification['schema_version'] == 1, 'handoff_contract')
    p6, p4 = specification['P6'], specification['P4']
    folder, launch, state = read_control(p6['control_name'], p6['root_commit'], p6['launch_sha256'])
    need(state.get('finished') is True and state.get('complete') is True and state.get('evaluation_matrix_complete') is True,
         'P6_full_matrix_not_complete')
    rows = process_inventory();require_idle(rows)
    need(not owned_instance(rows, launch), 'P6_owner_still_alive')
    need(not (data/'Locks/native-worker.lock.group-active.json').exists(), 'unresolved_native_group')
    pointer_path = h.member(data, p6['matrix_pointer_relative'])
    pointer = h.verified_pointer(data, pointer_path, seal, False)
    matrix = h.read(h.member(data, pointer['attempt_relative'])/'result.json');matrix_valid(matrix, p6['root_commit'])
    p4folder, p4launch, p4state = read_control(p4['control_name'], p4['root_commit'], p4['launch_sha256'])
    need(p4launch.get('launch_producer_sha256') == p4['launch_producer_sha256'], 'P4_launcher_source_changed')
    progress = h.read(p4folder/'progress.json')
    need(progress.get('control_root_commit') == p4['root_commit'], 'P4_progress_source_changed')
    mode = p4_barrier(p4state, progress, p4launch, rows, (p4folder/'publication.json').exists(),
                      (p4folder/'binding-publication-request.json').exists())
    return {'kind': 'axone_robustness_engineering_handoff_observation', 'schema_version': 1,
            'P6_manifest_sha256': pointer['manifest']['sha256'], 'P6_owner_instance_closed': True,
            'P4_barrier_mode': mode, 'P4_control_directory': str(p4folder),
            'P4_progress_record': {'bytes': (p4folder/'progress.json').stat().st_size,
                                   'sha256': h.sha((p4folder/'progress.json').read_bytes())},
            'actual_process_inventory': rows, 'models_or_builds_observed': 0,
            'this_snapshot_is_not_a_global_future_launch_lease': True}


def handoff_changed(observation):
    """Cheap monitor: stop our own P7 worker if the P4 publication is released."""
    folder = Path(observation['P4_control_directory'])
    if (folder/'publication.json').exists():
        return 'P4_publication_released'
    if observation['P4_barrier_mode'] == 'live_publication_wait':
        raw = (folder/'progress.json').read_bytes()
        if {'bytes': len(raw), 'sha256': h.sha(raw)} != observation['P4_progress_record']:
            return 'P4_publication_barrier_changed'
    return None
