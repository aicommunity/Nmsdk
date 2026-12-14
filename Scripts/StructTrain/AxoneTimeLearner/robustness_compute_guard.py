"""Read-only admission to the explicit P6/P4 handoff for a P7 engineering run."""
import json
from pathlib import Path
import subprocess
import re
from datetime import datetime, timedelta, timezone

import main_evaluation_lineage as h

CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
BUILD_NAMES = {'ninja.exe', 'cmake.exe', 'cl.exe', 'link.exe', 'msbuild.exe'}
MODEL_NAMES = {'neuromodelerconsole.exe', 'neuromodeler.exe', 'test_pulselib_storagecomponents.exe'}
RECOVERY_PRODUCER = '510ccec28cb7fbec7bc2ae39b91b5077d85a4923'
RECOVERY_SOURCE = CONTROL/'p6-frozen-matrix-recovery-producers-03'
RECOVERY_FILES = {'p6_frozen_reader_bootstrap.py','Resume-Server15P6FrozenMatrix.py',
                  'Own-Server15P6FrozenMatrix.py','Launch-Server15P6FrozenMatrix.ps1'}
COMPLETED_MODES = ('closed_training_matrix_read_back', 'completed_main_evaluation_read_back',
                   'completed_distributed_main_evaluation_read_back', 'accounted_310_parent_catalogue_read_back')


def contract(value):
    """Check the published request shape only; this never admits execution."""
    if type(value.get('schema_version')) is int and value['schema_version'] == 5:
        import accounted_compute_handoff as accounted
        return accounted.contract(value)
    if type(value.get('schema_version')) is int and value['schema_version'] == 4:
        need('completed_main_evaluation' not in value, 'ambiguous_main_handoff')
        previous = dict(value,schema_version=2);previous.pop('completed_distributed_main_evaluation',None)
        contract(previous)
        import distributed_main_completion as distributed
        distributed.reference_contract(value['completed_distributed_main_evaluation'])
        return
    if type(value.get('schema_version')) is int and value['schema_version'] == 3:
        previous = dict(value,schema_version=2); previous.pop('completed_main_evaluation',None)
        contract(previous)
        completed = value['completed_main_evaluation']
        need(all(type(completed.get(k)) is str and re.fullmatch('[0-9a-f]{40}',completed[k])
                 for k in ('root_commit','producer_root')) and
             type(completed.get('pointer_relative')) is str and completed['pointer_relative'].startswith('Seals/') and
             completed['pointer_relative'].endswith('/pointer.archive.json') and
             '..' not in completed['pointer_relative'].split('/') and '\\' not in completed['pointer_relative'] and
             type(completed.get('pointer_record')) is dict and
             type(completed['pointer_record'].get('bytes')) is int and completed['pointer_record']['bytes'] > 0 and
             type(completed['pointer_record'].get('sha256')) is str and
             re.fullmatch('[0-9a-f]{64}',completed['pointer_record']['sha256']), 'completed_main_handoff_binding')
        return
    need(value.get('kind') == 'axone_robustness_engineering_handoff_contract' and
        type(value.get('schema_version')) is int and value['schema_version'] == 2 and
        value.get('runtime_execution_allowed') is False and
        value.get('shared_preparation_lock_required') is True and
        value.get('P4_publication_while_engineering_is_active_allowed') is False and
        value.get('absence_of_model_processes_alone_is_sufficient') is False, 'handoff_contract')
    p6, p4 = value['P6'], value['P4']
    need(p6['control_name'] == 'lineage-evaluation-v5-matrix-control-02' and
        p6['root_commit'] == '41f4f1c4632c520791c84e19d747b8e751b0d879' and
        p6['matrix_pointer_relative'] == 'Seals/local-p6-group-matrix-41f4f1c4-execution-02/pointer.archive.json' and
        p6['owner_directory_relative'] == 'Reviews/p6-frozen-matrix-recovery-owner-01' and
        p6['recovery_producer_commit'] == RECOVERY_PRODUCER and
        p4['control_name'] == 'main-group-matrix-control-08' and
        p4['root_commit'] == '5c1638dd29560b806a1d551e2d5d38e741169d99', 'recovered_predecessors_only')
    need(all(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) for v in
        (p6['launch_sha256'],p4['launch_sha256'],p4['launch_producer_sha256'])), 'launch_digest')
    records = p6['recovery_source_records']
    need(type(records) is list and len(records) == 4 and
        {r['path'] for r in records} == {str(RECOVERY_SOURCE/name) for name in RECOVERY_FILES} and
        all(type(r['bytes']) is int and 0 < r['bytes'] <= 1024**2 and
            type(r['sha256']) is str and re.fullmatch('[0-9a-f]{64}',r['sha256']) for r in records),
        'recovery_source_inventory')


def closed_recovery_records(launch, job, owned, request, entry):
    """Validate captured metadata; caller must also read real files and seals."""
    need(job.get('kind') == 'axone_windows_owned_worker_result' and type(job.get('schema_version')) is int and
        job['schema_version'] == 1 and job.get('ownership_scope') == 'bound_windows_worker_job' and
        job.get('all_processes_closed') is True and job.get('execution') == 'completed' and
        job.get('validity') == 'valid' and type(job.get('returncode')) is int and job['returncode'] == 0 and
        job.get('child_resumed') is True and job.get('descendants_terminated') is False and
        job.get('loaded_native_files_captured_by_this_wrapper') is False, 'P6_closed_recovery_job')
    need(type(owned.get('pid')) is int and owned['pid'] == launch['process_id'] and
        owned.get('suspended_until_limits_applied') is True and
        job['job_name'] == owned['job_name'] == request['job_name'] and
        re.fullmatch(r'Local\\AxoneWorker-[0-9a-f-]{36}',job['job_name']) and
        job['process_times']['creation_filetime'] == owned['creation_filetime'] and
        int(job['process_times']['exit_filetime']) > int(owned['creation_filetime']), 'P6_recovery_identity')
    ticks = int(owned['creation_filetime'])
    observed = datetime(1601,1,1,tzinfo=timezone.utc)+timedelta(microseconds=ticks//10)
    stamp = observed.strftime('%Y-%m-%dT%H:%M:%S.')+f'{observed.microsecond:06d}0Z'
    need(stamp == launch['process_creation_utc'], 'P6_recovery_CIM_creation')
    need(entry['path'] == str(RECOVERY_SOURCE/'Resume-Server15P6FrozenMatrix.py') and
        request['entry'] == {'path':entry['path'],'size':entry['bytes'],'sha256':entry['sha256']} and
        request['python']['path'] == owned['executable'] ==
            r'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' and
        request['arguments'] == ['--producer-commit',RECOVERY_PRODUCER] and
        request['working_directory'] == r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p6-frozen-matrix-recovery-owner-01' and
        request['memory_bytes'] == 22*1024**3 and type(request['memory_bytes']) is int and
        request['maximum_processes'] == 64 and type(request['maximum_processes']) is int and
        request['maximum_wall_seconds'] == 604800 and type(request['maximum_wall_seconds']) is int,
        'P6_recovery_entry_or_limits')


def recovery_owner(data, specification, launch):
    from main_capacity import record
    records = specification['recovery_source_records']
    cache = Path(r'C:\Projects\nmsdk-axone-timelearner')
    # Read exact bytes rather than using the text helper for Git blobs.
    git = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    for row in records:
        path = Path(row['path']).resolve(strict=True)
        need(record(path) == {k:row[k] for k in ('bytes','sha256')}, 'P6_recovery_source_changed')
        p = subprocess.run([git,'-c','gc.auto=0','-C',str(cache),'show',
            RECOVERY_PRODUCER+':'+h.SCRIPTS+path.name],capture_output=True,timeout=120)
        need(p.returncode == 0 and p.stdout == path.read_bytes(), 'P6_recovery_unpublished_source')
    folder = h.member(data,specification['owner_directory_relative'])
    need(folder == data/'Reviews/p6-frozen-matrix-recovery-owner-01', 'P6_recovery_owner_scope')
    job, owned, request = [h.read(folder/name) for name in ('result.json','owned-process.json','request.json')]
    entry = next(row for row in records if Path(row['path']).name == 'Resume-Server15P6FrozenMatrix.py')
    closed_recovery_records(launch,job,owned,request,entry)
    return {'owner_result_record':record(folder/'result.json'),'kernel_creation_filetime':owned['creation_filetime'],
            'job_name':job['job_name'],'all_processes_closed':True,'startup_source_verified':True}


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
    contract(specification)
    p6, p4 = specification['P6'], specification['P4']
    folder, launch, state = read_control(p6['control_name'], p6['root_commit'], p6['launch_sha256'])
    need(launch.get('kind') == 'axone_P6_frozen_matrix_recovery_launch' and
        launch.get('controller_source_commit') == state.get('controller_source_commit') == RECOVERY_PRODUCER and
        launch.get('control_root_commit') == '5a7068e2e8954cc627474e32cb85e2cb02e809a8' and
        launch.get('output') == str(data/'Experiments/local-p6-group-matrix-41f4f1c4-execution-02'),
        'P6_recovery_control_binding')
    need(state.get('finished') is True and state.get('complete') is True and state.get('evaluation_matrix_complete') is True,
         'P6_full_matrix_not_complete')
    rows = process_inventory();require_idle(rows)
    need(not owned_instance(rows, launch), 'P6_owner_still_alive')
    closure = recovery_owner(data,p6,launch)
    need(not (data/'Locks/native-worker.lock.group-active.json').exists(), 'unresolved_native_group')
    pointer_path = h.member(data, p6['matrix_pointer_relative'])
    pointer = h.verified_pointer(data, pointer_path, seal, False)
    matrix = h.read(h.member(data, pointer['attempt_relative'])/'result.json');matrix_valid(matrix, p6['root_commit'])
    if specification['schema_version'] == 5:
        import accounted_compute_handoff as accounted
        main = accounted.readback(data, specification, seal)
        return {'kind':'axone_robustness_engineering_handoff_observation','schema_version':4,
                'P6_manifest_sha256':pointer['manifest']['sha256'],'P6_owner_instance_closed':True,
                'P6_recovery_owner':closure,'P4_terminal_readback':main,
                'P4_barrier_mode':accounted.MODE,'actual_process_inventory':rows,'models_or_builds_observed':0,
                'this_snapshot_is_not_a_global_future_launch_lease':True}
    if specification['schema_version'] == 4:
        main = distributed_readback(data,specification['completed_distributed_main_evaluation'],seal)
        return {'kind':'axone_robustness_engineering_handoff_observation','schema_version':3,
                'P6_manifest_sha256':pointer['manifest']['sha256'],'P6_owner_instance_closed':True,
                'P6_recovery_owner':closure,'P4_terminal_readback':main,
                'P4_barrier_mode':'completed_distributed_main_evaluation_read_back',
                'actual_process_inventory':rows,'models_or_builds_observed':0,
                'this_snapshot_is_not_a_global_future_launch_lease':True}
    if specification['schema_version'] == 3:
        from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_completed as completed
        main = completed.handoff(data,specification['completed_main_evaluation'],seal)
        return {'kind':'axone_robustness_engineering_handoff_observation','schema_version':2,
                'P6_manifest_sha256':pointer['manifest']['sha256'],'P6_owner_instance_closed':True,
                'P6_recovery_owner':closure,'P4_terminal_readback':main,
                'P4_barrier_mode':'completed_main_evaluation_read_back',
                'P4_control_directory':str(completed.QUEUE.parent),'actual_process_inventory':rows,
                'models_or_builds_observed':0,'this_snapshot_is_not_a_global_future_launch_lease':True}
    p4folder, p4launch, p4state = read_control(p4['control_name'], p4['root_commit'], p4['launch_sha256'])
    need(p4launch.get('launch_producer_sha256') == p4['launch_producer_sha256'], 'P4_launcher_source_changed')
    progress = h.read(p4folder/'progress.json')
    need(progress.get('control_root_commit') == p4['root_commit'], 'P4_progress_source_changed')
    terminal_readback = None
    if p4state.get('finished') is True and p4state.get('complete') is True:
        import p4_completed_handoff
        terminal_readback = p4_completed_handoff.readback(data, p4folder, p4launch, p4state, progress, seal,
                                                        owned_instance(rows, p4launch))
        mode = 'closed_training_matrix_read_back'
    else:
        mode = p4_barrier(p4state, progress, p4launch, rows, (p4folder/'publication.json').exists(),
                          (p4folder/'binding-publication-request.json').exists())
    return {'kind': 'axone_robustness_engineering_handoff_observation', 'schema_version': 1,
            'P6_manifest_sha256': pointer['manifest']['sha256'], 'P6_owner_instance_closed': True,
            'P6_recovery_owner':closure,
            'P4_terminal_readback': terminal_readback,
            'P4_barrier_mode': mode, 'P4_control_directory': str(p4folder),
            'P4_progress_record': {'bytes': (p4folder/'progress.json').stat().st_size,
                                   'sha256': h.sha((p4folder/'progress.json').read_bytes())},
            'actual_process_inventory': rows, 'models_or_builds_observed': 0,
            'this_snapshot_is_not_a_global_future_launch_lease': True}


def distributed_readback(data,specification,seal):
    """Use the published input adapter; retain the old Native uncertainty."""
    import distributed_main_completion as distributed
    adapter_path = CONTROL/'qualified-science234-source-01/Seal-Server15Attempt.py'
    producer = '2d04f864c50668c291dc60a165a0fe94d2f7835a'
    git = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    published = subprocess.check_output([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',
        r'C:\Projects\nmsdk-axone-timelearner','show',producer+':'+h.SCRIPTS+'Seal-Server15Attempt.py'],creationflags=0x08000000)
    need(adapter_path.read_bytes().replace(b'\r\n',b'\n') == published, 'distributed_input_adapter_not_published')
    adapter = h.load('P7_distributed_main_input_adapter',adapter_path)
    return distributed.handoff(data,specification,seal,adapter)


def handoff_changed(observation):
    """Stop our own P7 work if its actual predecessor boundary changes."""
    if observation['P4_barrier_mode'] == 'accounted_310_parent_catalogue_read_back':
        import accounted_compute_handoff as accounted
        return accounted.changed(observation)
    if observation['P4_barrier_mode'] in ('completed_main_evaluation_read_back','completed_distributed_main_evaluation_read_back'):
        from main_capacity import record
        value = observation['P4_terminal_readback']
        rows = [value['matrix_pointer'],*value['control_records'],*value.get('authority_evidence_records',[])]
        for row in rows:
            path = Path(row['path'])
            if not path.is_file() or record(path) != {k:row[k]for k in ('bytes','sha256')}:
                return 'completed_P6_or_P4_record_changed'
        return None
    folder = Path(observation['P4_control_directory'])
    if observation['P4_barrier_mode'] == 'closed_training_matrix_read_back':
        from main_capacity import record
        value = observation['P4_terminal_readback']
        for name, expected in value['control_records'].items():
            path = folder/name
            if not path.is_file() or record(path) != expected:return 'P4_closed_control_changed'
        path = Path(value['matrix_pointer']['path'])
        if not path.is_file() or record(path) != {k:value['matrix_pointer'][k] for k in ('bytes','sha256')}:
            return 'P4_closed_matrix_pointer_changed'
        return None
    if (folder/'publication.json').exists():
        return 'P4_publication_released'
    if observation['P4_barrier_mode'] == 'live_publication_wait':
        raw = (folder/'progress.json').read_bytes()
        if {'bytes': len(raw), 'sha256': h.sha(raw)} != observation['P4_progress_record']:
            return 'P4_publication_barrier_changed'
    return None
