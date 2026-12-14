"""Read retained readiness21 evidence without touching node paths or running models.

The original Windows backend verifies node files while it owns the process.
This reader checks the copied records and their mutual bindings; a retained
module snapshot is not a lifetime loader closure or a new numerical comparison.
"""
from collections import Counter
import json
from pathlib import Path, PureWindowsPath
import re
import xml.etree.ElementTree as ET
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


def need(value, reason):
    if not value:
        raise ValueError('readiness21_closed_'+reason)


def read(path, maximum=64*1024**2):
    path = Path(path)
    need(0 < path.stat().st_size <= maximum, 'json_size')
    return json.loads(path.read_bytes())


def windows(path):
    value = PureWindowsPath(path)
    need(value.is_absolute() and '..' not in value.parts, 'node_absolute_path')
    return str(value).casefold()


def content(row):
    need(type(row) is dict and type(row.get('size')) is int and row['size'] >= 0 and
         type(row.get('sha256')) is str and re.fullmatch('[0-9a-f]{64}', row['sha256']), 'file_record')
    return row['size'], row['sha256']


def runtime_binding(runtime, template, policy, identity_function, digest_function):
    need(runtime['schema_version'] == template['schema_version'] == 2, 'runtime_schema')
    need(runtime['source_closure'] == template['source_closure'] and
         runtime['source_closure']['root']['head'] == policy['compiled_root'], 'source_origin')
    need(runtime['compiled_origin_compiler'] == template['compiler'] and
         runtime['compiled_origin_build_flags'] == template['build_flags'] and
         runtime['compiler_provenance_copy_only'] is True, 'compiled_origin')
    for key in ('executable', 'app_ini', 'compiler', 'windows_backend'):
        need(content(runtime[key]) == content(template[key]), 'compiled_file_changed_'+key)
    origin = PureWindowsPath(template['executable']['path']).parent
    target = PureWindowsPath(policy['node_runtime'])
    def declared(rows, base):
        result = {}
        for row in rows:
            path = PureWindowsPath(row['path']); relative = path.relative_to(base)
            need(not relative.is_absolute() and '..' not in relative.parts, 'runtime_member_escape')
            key = str(relative).casefold();need(key not in result, 'duplicate_runtime_member')
            result[key] = content(row)
        return result
    old = declared([template['executable'], template['app_ini'], *template['resolved_libraries']], origin)
    new = declared([runtime['executable'], runtime['app_ini'], *runtime['resolved_libraries']], target)
    need(old == new, 'runtime_members_changed')
    need(windows(runtime['windows_source_root']) == windows(policy['node_sdk']) and
         windows(runtime['windows_backend']['path']) == windows(PureWindowsPath(policy['node_sdk'])/
             'Scripts/StructTrain/TimeLearner/windows_process.py'), 'node_source_paths')
    need(runtime['build_flags']['axon_supervisor_sha256'] == policy['native_controller_sha256'] and
         runtime['build_flags']['portable_policy_sha256'] == policy['native_launch_policy_sha256'] and
         runtime['build_flags']['original_recipe_sha256'] == policy['original_recipe_record']['sha256'], 'runtime_controller')
    identity = identity_function(runtime)
    need(runtime['runtime_identity'] == identity and
         runtime['runtime_fingerprint'] == digest_function(identity) == policy['runtime_fingerprint'], 'runtime_fingerprint')
    return dict(compiled_contents_equal=True, deployment_paths_preserved=True,
                node_path_existence_checked_on_server15=False, fingerprint=runtime['runtime_fingerprint'])


def process_binding(process, identity, request, specification, runtime, policy, expected):
    need(process.get('kind') == 'timelearner_windows_process_result' and process.get('schema_version') == 1 and
         process.get('all_processes_closed') is True, 'actual_process_not_closed')
    need(identity['pid'] == policy['native_pid'] and
         identity['creation_filetime'] == process['process_times']['creation_filetime'] == policy['native_creation_filetime'] and
         int(process['process_times']['exit_filetime']) >= int(identity['creation_filetime']), 'native_identity')
    need(identity['suspended_until_limits_applied'] is True and process['child_resumed'] is True and
         identity['job_name'] == request['job_name'] == process['job_name'], 'job_identity')
    need(windows(identity['executable']) == windows(runtime['executable']['path']) and
         identity['runtime_fingerprint'] == runtime['runtime_fingerprint'] and request['runtime'] == runtime,
         'process_runtime_binding')
    need(specification['kind'] == 'timelearner_native_test_gate' and specification['schema_version'] == 7 and
         specification['expected_test_ids'] == list(expected) and specification['cooperative_runtime_capture'] is True and
         specification['maximum_wall_seconds'] == request['maximum_wall_seconds'] == 86400 and
         specification['process_limits'] == dict(memory_bytes=8*1024**3, maximum_processes=8) and
         request['memory_bytes'] == 8*1024**3 and request['maximum_processes'] == 8, 'original_native_limits')
    need(windows(specification['source_root']) == windows(policy['node_sdk']) and
         windows(specification['runtime_manifest']) == windows(PureWindowsPath(policy['node_output'])/'runtime.json') and
         windows(request['working_directory']) == windows(policy['node_runtime']), 'request_node_paths')
    args = request['arguments']
    need(type(args) is list and len(args) == 4 and
         args[0] == '--gtest_filter='+':'.join(expected), 'exact_unsplit_filter')
    need(args[1].startswith('--gtest_output=xml:') and
         windows(args[1][len('--gtest_output=xml:'):]) == windows(PureWindowsPath(policy['node_output'])/'native-gate/native.xml') and
         args[2:4] == ['--timelearner-capture-directory', str(PureWindowsPath(policy['node_output'])/'native-gate/process')],
         'capture_arguments')
    return dict(actual_pid=identity['pid'], creation_filetime=identity['creation_filetime'],
                all_processes_closed=True, original_limits_preserved=True)


def capture_binding(process, identity, ready, ack, boundary, loaded, runtime):
    expected = dict(kind='native_runtime_capture_ready', schema_version=2,
                    pid=identity['pid'], creation_filetime=identity['creation_filetime'])
    need(ready == expected and ack == {**expected, 'kind':'native_runtime_capture_ack'}, 'capture_handshake')
    need(process['validity'] == 'valid' and process['runtime_provenance'] == 'loaded_files_captured' and
         process['cooperative_capture'] == 'completed', 'capture_result')
    def mapping(rows):
        need(type(rows) is list and bool(rows), 'empty_module_snapshot')
        result = {}
        for row in rows:
            path = windows(row['path']);need(path not in result, 'duplicate_module_snapshot')
            result[path] = content(row)
        return result
    observed, at_boundary = mapping(loaded), mapping(boundary)
    need(all(observed.get(path) == row for path, row in at_boundary.items()), 'boundary_not_retained')
    executable = windows(runtime['executable']['path'])
    need(observed.get(executable) == at_boundary.get(executable) == content(runtime['executable']), 'loaded_executable')
    declared = {windows(row['path']):content(row) for row in [runtime['executable'], *runtime['resolved_libraries']]}
    for path in observed.keys() & declared.keys():
        need(observed[path] == declared[path], 'loaded_declared_file_changed')
    return dict(complete=True, cooperative_handshake_bound=True, observed_files=len(observed),
                boundary_files=len(at_boundary), declared_runtime_files_observed=len(observed.keys() & declared.keys()),
                declared_runtime_files_not_observed=sorted(declared.keys()-observed.keys()),
                node_file_existence_checked_on_server15=False, lifetime_loader_closure_attested=False)


def junit_reading(path, expected, audit):
    """Keep partial/malformed XML as incomplete evidence, never turn it into zero failures."""
    path = Path(path)
    if not path.exists():
        return dict(complete=False, status='missing', observed=None, failed_test_ids=None,
                    missing_test_ids=None, all_tests_passed=None, error='original_junit_missing')
    need(path.stat().st_size <= 64*1024**2, 'junit_size')
    try:
        inventory = audit(path, list(expected), full_names=True)
        return dict(complete=True, status='complete', inventory=inventory,
                    all_tests_passed=inventory['assertion_status'] == 'passed')
    except (EvidenceError, OSError, ET.ParseError, ValueError, TypeError, KeyError) as error:
        # Audit failures are retained evidence. KeyboardInterrupt/SystemExit
        # still escape, and the original XML bytes remain in the sealed archive.
        value = dict(complete=False, status='incomplete_or_invalid', error=str(error),
                     observed=None, failed_test_ids=None, missing_test_ids=None, all_tests_passed=None)
        try:
            root = ET.parse(path).getroot();cases = list(root.iter('testcase'))
            ids = [row.get('classname', '')+'.'+row.get('name', '') for row in cases]
            value.update(observed=len(ids), missing_test_ids=sorted(set(expected)-set(ids)),
                         unexpected_test_ids=sorted(set(ids)-set(expected)), duplicate_test_ids=sorted(x for x,n in Counter(ids).items() if n>1),
                         failed_test_ids=[name for name,row in zip(ids,cases) if row.find('failure') is not None or row.find('error') is not None],
                         unfinished_test_ids=[name for name,row in zip(ids,cases) if row.get('status')!='run' or
                             row.get('result')!='completed' or row.find('skipped') is not None])
        except ET.ParseError as parse_error:
            value['xml_parse_error'] = str(parse_error)
        return value


def engineering_acceptance(document, process, capture, junit):
    consistent = False
    if junit['complete']:
        inv = junit['inventory']
        consistent = ((inv['assertion_status'] == 'passed' and process['execution'] == 'completed' and process['returncode'] == 0) or
                      (inv['assertion_status'] == 'failed' and process['execution'] == 'process_error' and process['returncode'] == 1))
        need(document.get('gate', {}).get('inventory') == inv, 'producer_junit_disagrees')
    accepted = bool(document['complete'] and document['native_checks_passed'] and junit['complete'] and
                    junit['all_tests_passed'] and capture['complete'] and consistent and
                    not process.get('descendants_terminated', False))
    return dict(engineering_gate_accepted=accepted, execution_junit_consistent=consistent,
                original_native_checks_passed=document['native_checks_passed'],
                original_models_executed=document['models_executed'], independent_reading_complete=True,
                models_executed_by_reader=False, full_P8_accepted=False, classification_evaluated=False)
