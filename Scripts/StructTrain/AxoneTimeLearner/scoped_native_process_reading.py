"""Bind a retained scoped Native process to its declared runtime and limits.

No process creation or replay. Physical bytes, archive/seal, loaded-file capture,
JUnit inventory and all scientific windows need separate independent reading.
"""
import math
from pathlib import PureWindowsPath


def need(value, reason):
    if not value:
        raise ValueError('scoped_native_'+reason)


def windows(path):
    need(type(path) is str and bool(path), 'path_string')
    value = PureWindowsPath(path)
    need(value.is_absolute() and '..' not in value.parts, 'absolute_node_path')
    return str(value).casefold()


def filetime(value):
    need(type(value) is str and value.isdecimal() and int(value) > 0, 'kernel_filetime')
    return int(value)


def audit_process_binding(process, identity, request, specification, runtime, *,
                          expected_test_ids, expected_pid, expected_creation_filetime,
                          gate_directory, source_root, runtime_manifest_path, native_limits):
    need(type(expected_test_ids) is list and 1 <= len(expected_test_ids) <= 128 and
         all(type(name) is str and bool(name) and not any(x in name for x in ('*', '?', ':', '\0'))
             for name in expected_test_ids) and len(set(expected_test_ids)) == len(expected_test_ids),
         'external_exact_test_ids')
    need(type(expected_pid) is int and expected_pid > 0, 'external_native_pid')
    filetime(expected_creation_filetime)
    need(set(native_limits) == {'memory_bytes', 'maximum_processes', 'maximum_wall_seconds'} and
         type(native_limits['memory_bytes']) is int and 32*1024**2 <= native_limits['memory_bytes'] <= 64*1024**3 and
         type(native_limits['maximum_processes']) is int and 1 <= native_limits['maximum_processes'] <= 64 and
         type(native_limits['maximum_wall_seconds']) in (int, float) and
         math.isfinite(native_limits['maximum_wall_seconds']) and .1 <= native_limits['maximum_wall_seconds'] <= 86400,
         'external_native_limits')
    gate = PureWindowsPath(gate_directory)
    windows(gate_directory); windows(source_root); windows(runtime_manifest_path)
    need(process.get('kind') == 'timelearner_windows_process_result' and process.get('schema_version') == 1 and
         process.get('all_processes_closed') is True and process.get('child_resumed') is True and
         process.get('descendants_terminated') is False, 'closed_unforced_native')
    need(type(process.get('returncode')) is int and
         (process.get('execution'), process['returncode']) in (('completed', 0), ('process_error', 1)),
         'closed_execution_outcome')
    times = process['process_times']
    need(type(identity['pid']) is int and identity['pid'] == expected_pid and
         identity['creation_filetime'] == times['creation_filetime'] == expected_creation_filetime and
         filetime(times['exit_filetime']) >= filetime(times['creation_filetime']), 'native_kernel_identity')
    for key in ('kernel_time_100ns', 'user_time_100ns'):
        need(type(times[key]) is str and times[key].isdecimal(), 'native_processor_times')
    need(identity['suspended_until_limits_applied'] is True and
         type(identity['job_name']) is str and bool(identity['job_name']) and
         identity['job_name'] == request['job_name'] == process['job_name'], 'bound_windows_job')
    need(runtime['schema_version'] == 2 and
         runtime['build_flags']['windows_backend_sha256'] == runtime['windows_backend']['sha256'],
         'runtime_backend_contract')
    need(windows(identity['executable']) == windows(runtime['executable']['path']) and
         identity['runtime_fingerprint'] == runtime['runtime_fingerprint'] and
         request['runtime'] == runtime, 'process_runtime_binding')
    need(windows(runtime['windows_source_root']) == windows(source_root) and
         windows(runtime['windows_backend']['path']) ==
             windows(str(PureWindowsPath(source_root)/'Scripts/StructTrain/TimeLearner/windows_process.py')),
         'backend_source_path')
    need(specification['kind'] == 'timelearner_native_test_gate' and specification['schema_version'] == 7 and
         specification['expected_test_ids'] == expected_test_ids and
         specification['cooperative_runtime_capture'] is True and specification['artifact_directories'] == {},
         'exact_native_gate')
    need(specification['process_limits'] == {key: native_limits[key] for key in ('memory_bytes', 'maximum_processes')} and
         specification['maximum_wall_seconds'] == native_limits['maximum_wall_seconds'] and
         all(type(request[key]) is int and request[key] == native_limits[key]
             for key in ('memory_bytes', 'maximum_processes')) and
         type(request['maximum_wall_seconds']) in (int, float) and
         math.isfinite(request['maximum_wall_seconds']) and
         request['maximum_wall_seconds'] == native_limits['maximum_wall_seconds'],
         'declared_native_limits_preserved')
    need(windows(specification['source_root']) == windows(source_root) and
         windows(specification['runtime_manifest']) == windows(runtime_manifest_path) and
         windows(request['working_directory']) == windows(str(PureWindowsPath(runtime['executable']['path']).parent)),
         'runtime_and_source_paths')
    arguments = request['arguments']
    need(type(arguments) is list and len(arguments) == 4 and
         arguments[0] == '--gtest_filter='+':'.join(expected_test_ids), 'one_exact_unsplit_filter')
    need(type(arguments[1]) is str and arguments[1].startswith('--gtest_output=xml:') and
         windows(arguments[1][len('--gtest_output=xml:'):]) == windows(str(gate/'native.xml')) and
         arguments[2] == '--timelearner-capture-directory' and
         windows(arguments[3]) == windows(str(gate/'process')), 'owned_capture_and_junit_paths')
    return dict(complete=True, actual_pid=expected_pid, creation_filetime=expected_creation_filetime,
                all_processes_closed=True, unforced=True, native_limits=dict(native_limits),
                execution=process['execution'], returncode=process['returncode'],
                exact_runtime_and_process_records_bound=True,
                physical_runtime_bytes_verified_by_this_component=False,
                loaded_module_capture_verified_by_this_component=False,
                junit_and_scientific_windows_verified_by_this_component=False,
                native_executed_by_reader=False, full_P8_accepted=False)
