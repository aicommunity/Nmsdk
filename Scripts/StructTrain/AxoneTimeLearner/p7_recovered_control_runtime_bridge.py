"""Bind admitted full-P7 artifacts to legacy control manifests without replay.

Pure evidence checks only. The caller must bind closed owners, hash actual files,
and verify native lifecycle/parity through the existing independent readers.
Different declared roles retain their original fingerprints; neither is edited.
"""
import copy
from pathlib import PurePosixPath, PureWindowsPath
import re

import full_bound_p7_build as full
import full_bound_p7_codegen_recovery as recovery
from Scripts.StructTrain.TimeLearner.runtime import BUILD_KEYS, digest_json, runtime_content_identity

D = PureWindowsPath('E:/Nmsdk-AxoneTimeLearner-Data')
ARTIFACT_RUNTIME = D/'Reviews/full-bound-p7411-build-02/runtime'
EXE = 'Test_PulseLib_StorageComponents.exe'
CASES = ('serial_0', *('parallel_'+str(i) for i in range(10)))
ARTIFACT_EXTRA = frozenset(('closed_build_proof_sha256','closed_build_owner_sha256',
    'source_corpus_inventory_sha256','linked_inventory_sha256','artifact_controller_sha256',
    'windows_backend_sha256','role','compiled_base_root','compiled_cpp_root','execution_root',
    'compiled_bin','full_current_sdk_rebuilt','common_corpus_directory','qt_conf_sha256','scientific_P7_admitted',
    'build_wrapper_root','build_wrapper_bin','original_build_owner_complete','original_build_natural_closure',
    'build_origin','read_only_physical_recovery'))
GATE_EXTRA = frozenset(('role','windows_backend_sha256','resolved_compiler_info_sha256','axon_supervisor_sha256'))


def need(condition, reason):
    if not condition:raise ValueError('P7_runtime_bridge_'+reason)


def win(value):
    need(type(value) is str and value and '\0' not in value, 'path_string')
    path = PureWindowsPath(value)
    need(path.is_absolute() and '..' not in path.parts, 'absolute_windows_path')
    return path


def content(row):
    need(type(row) is dict and type(row['size']) is int and row['size'] > 0 and
         type(row['sha256']) is str and re.fullmatch('[0-9a-f]{64}',row['sha256']), 'file_content_record')
    win(row['path'])
    return dict(bytes=row['size'],sha256=row['sha256'])


def inventory(value):
    need(type(value) is dict and 4 <= len(value) <= 130, 'runtime_inventory')
    folded = set()
    for name,row in value.items():
        need(type(name) is str and name and '\\' not in name and ':' not in name and '\0' not in name and
             not PurePosixPath(name).is_absolute() and all(p not in ('','.','..') for p in name.split('/')) and
             name.casefold() not in folded and type(row) is dict and set(row) == {'bytes','sha256'} and
             type(row['bytes']) is int and row['bytes'] > 0 and type(row['sha256']) is str and
             re.fullmatch('[0-9a-f]{64}',row['sha256']), 'runtime_member')
        folded.add(name.casefold())
        need(name in (EXE,'NeuroModelerConsole.ini','qt.conf') or name.lower().endswith('.dll'), 'unexpected_runtime_asset')
    need({EXE,'NeuroModelerConsole.ini','qt.conf'} <= set(value) and
         any(PurePosixPath(n).name.casefold() == 'qt5core.dll' for n in value), 'minimal_runtime_assets')
    return copy.deepcopy(value)


def identity(manifest):
    need(type(manifest) is dict and type(manifest['schema_version']) is int and manifest['schema_version'] == 2 and
         manifest['loaded_process_files'] is None, 'prospective_manifest_scope')
    projected = runtime_content_identity(manifest)
    need(manifest['runtime_identity'] == projected and manifest['runtime_fingerprint'] == digest_json(projected),
         'manifest_identity_or_fingerprint')


def manifest_files(manifest, root, expected):
    observed = {}
    for row in [manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries']]:
        path = win(row['path'])
        need(path.is_relative_to(root), 'file_outside_runtime')
        name = path.relative_to(root).as_posix()
        need(name.casefold() not in {n.casefold() for n in observed}, 'duplicate_runtime_record')
        observed[name] = content(row)
    need(win(manifest['executable']['path']) == root/EXE and
         win(manifest['app_ini']['path']) == root/'NeuroModelerConsole.ini', 'runtime_entry_paths')
    need(all(win(row['path']).suffix.lower() == '.dll' for row in manifest['resolved_libraries']), 'library_record_type')
    need(observed == {k:v for k,v in expected.items() if k != 'qt.conf'}, 'exe_ini_relative_dll_roster')


def loader(value):
    need(type(value) is dict and set(value) == {'PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM'} and
         type(value['PATH']) is str and value['PATH'] and '\0' not in value['PATH'] and
         value['QT_PLUGIN_PATH'] is None and value['QT_QPA_PLATFORM'] == 'offscreen', 'explicit_loader_environment')
    return copy.deepcopy(value)


def admit_artifact(manifest, admission, build, *, base_flags, supervisor, compiler_info):
    """Consume closed artifact451 and the explicitly negative449 origin."""
    identity(manifest)
    need(admission['complete'] is True and admission['physical_inputs_rechecked'] is True and
         admission['required_linked_ids'] == 16751 and admission['runtime_fingerprint'] == manifest['runtime_fingerprint'] and
         all(admission[k] is False for k in ('compiler_executed','executable_invoked','models_executed',
                                           'native_execution_allowed','scientific_P7_admitted')),
         'accepted_full_artifact_scope')
    need(build['kind']=='axone_retained_codegen_physical_context' and 'complete' not in build and
         'finished' not in build and build['compiled_base_root']==full.BASE_ROOT and
         build['models_executed'] is False and build['scientific_P7_admitted'] is False,
         'explicit_retained_codegen_context')
    origin=build['original_negative_origin']
    need(origin['original_build_owner_complete'] is False and origin['original_build_natural_closure'] is False and
         origin['original_build_execution']=='descendants_remaining' and origin['original_forced_helper']==recovery.HELPER and
         origin['compiler_returncode']==origin['linker_returncode']==0 and origin['listed_scientific_conditions']==16740 and
         origin['read_only_physical_audit_allowed'] is True and origin['models_executed'] is False and
         origin['scientific_P7_admitted'] is False and admission['original_negative_origin']==origin and
         admission['original_build_owner_promoted'] is False and admission['compiler_or_linker_replayed'] is False,
         'unpromoted_negative_build_origin')
    listed = build['linked_bound_p7_inventory']
    need(listed['complete'] is True and listed['scientific_cases'] == 16740 and listed['control_cases'] == 11 and
         listed['total_cases'] == 16751 and listed['test_bodies_executed'] is False, 'full_bound_ids')
    root,bin_head = full.commit(build['root_commit']),full.commit(build['bin_commit'])
    need(dict(root_commit=root,bin_commit=bin_head)==recovery.artifacts.EXECUTION and
         build['wrapper_producer_root']==recovery.artifacts.WRAPPER['root_commit'] and
         build['wrapper_producer_bin']==recovery.artifacts.WRAPPER['bin_commit'], 'exact_recovered_source_roles')
    cpp = build['compiled_test_source_origin']
    need(root != full.BASE_ROOT and cpp['cpp_root_commit'] == '4bd84ca765e4967d3cc3cab9c016a2702af1ff8e' and
         cpp['cpp_tree_oid'] == '7be5429f03512cf3de779e35a6e3b6aa5f4e2719' and cpp['control_root_commit'] == root and
         cpp['bin_commit'] == bin_head and cpp['frozen_cpp_scope_reused'] is True, 'frozen_compiled_cpp_origin')
    source = manifest['source_closure']
    execution = build['execution_source_identity']
    need(set(source) == {'root','Bin',*full.LIBRARIES} and
         all(row['status'] == '' and (name == 'root' or row['recorded_gitlink'] == row['head'])
             for name,row in source.items()) and source['root']['head'] == root and source['Bin']['head'] == bin_head and
         all(source[name]['head'] == value for name,value in full.LIBRARIES.items()) and
         execution['execution_root'] == root and execution['bin_commit'] == bin_head and execution['compiled_base_root'] == full.BASE_ROOT and
         execution['execution_source_closure'] == source and execution['compiled_library_links'] == full.LIBRARIES and
         execution['full_current_sdk_rebuilt'] is False and admission['execution_source_identity'] == execution,
         'exact_execution_source_and_six_library_links')
    sdk = PureWindowsPath('C:/Projects/nmsdk-axone-sdks')/root[:8]
    need(win(manifest['windows_source_root']) == sdk and
         win(manifest['windows_backend']['path']) == sdk/'Scripts/StructTrain/TimeLearner/windows_process.py' and
         win(supervisor['path']) == sdk/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
         'frozen_execution_backend_and_supervisor')
    content(supervisor);content(compiler_info);content(manifest['compiler'])
    backend = content(manifest['windows_backend'])
    expected = inventory(admission['runtime_inventory'])
    manifest_files(manifest,ARTIFACT_RUNTIME,expected)
    need(content(manifest['executable']) == dict(bytes=build['executable']['bytes'],sha256=build['executable']['sha256']) and
         win(build['executable']['path']) == ARTIFACT_RUNTIME/EXE, 'original_compiled_executable')
    auxiliary = manifest['runtime_auxiliary_files']
    need(set(auxiliary) == {'qt.conf'} and win(auxiliary['qt.conf']['path']) == ARTIFACT_RUNTIME/'qt.conf' and
         content(auxiliary['qt.conf']) == expected['qt.conf'], 'actual_qt_conf')
    need(type(base_flags) is dict and base_flags and set(base_flags) <= BUILD_KEYS and
         all(type(k) is str and type(v) is str and '\0' not in v for k,v in base_flags.items()) and
         win(base_flags['CMAKE_CXX_COMPILER']) == win(manifest['compiler']['path']), 'base_compiler_flags')
    flags = manifest['build_flags']
    need(flags['original_build_owner_complete']==flags['original_build_natural_closure']=='false' and
         flags['build_origin']=='retained_codegen_after_vctip_wait_failure' and flags['read_only_physical_recovery']=='true' and
         flags['build_wrapper_root']==recovery.artifacts.WRAPPER['root_commit'] and
         flags['build_wrapper_bin']==recovery.artifacts.WRAPPER['bin_commit'], 'manifest_negative_origin_flags')
    need(set(flags) == set(base_flags)|ARTIFACT_EXTRA and all(flags[k] == v for k,v in base_flags.items()),
         'artifact_base_flags_or_unknown_extensions')
    need(flags['role'] == 'axon_full_bound_p7_scoped_extension' and flags['windows_backend_sha256'] == backend['sha256'] and
         flags['compiled_base_root'] == full.BASE_ROOT and flags['compiled_cpp_root'] == '4bd84ca765e4967d3cc3cab9c016a2702af1ff8e' and
         flags['execution_root'] == root and flags['compiled_bin'] == bin_head and
         flags['full_current_sdk_rebuilt'] == flags['scientific_P7_admitted'] == 'false' and
         flags['common_corpus_directory'] == build['materialized_source_directory'] and
         flags['qt_conf_sha256'] == expected['qt.conf']['sha256'], 'artifact_compiled_context')
    for key in ('closed_build_proof_sha256','closed_build_owner_sha256','source_corpus_inventory_sha256',
                'linked_inventory_sha256','artifact_controller_sha256'):
        need(type(flags[key]) is str and re.fullmatch('[0-9a-f]{64}',flags[key]), 'artifact_provenance_digest')
    need(win(flags['common_corpus_directory']).parent == PureWindowsPath('C:/Projects') and
         re.fullmatch('axp7-'+bin_head[:12]+'-[0-9]{2}',win(flags['common_corpus_directory']).name), 'compiled_common_corpus')
    loader(manifest['loader_environment'])
    return dict(kind='axone_full_P7_artifact_control_runtime_bridge',schema_version=1,
        artifact_fingerprint=manifest['runtime_fingerprint'],execution_root=root,bin_commit=bin_head,
        source_root=str(sdk),source_closure=copy.deepcopy(source),runtime_inventory=expected,
        compiler=copy.deepcopy(manifest['compiler']),windows_backend=copy.deepcopy(manifest['windows_backend']),
        base_flags=copy.deepcopy(base_flags),supervisor=copy.deepcopy(supervisor),compiler_info=copy.deepcopy(compiler_info),
        common_corpus_directory=flags['common_corpus_directory'],
        artifact_loader_environment=copy.deepcopy(manifest['loader_environment']),
        physical_file_rehash_required=True,closed_owner_binding_required=True,
        native_execution_authorized=False,scientific_P7_admitted=False,
        original_build_owner_promoted=False,artifact451_natural_owner_required=True)


def prospective_gate(context, directory, *, loader_environment):
    root = win(directory)
    need(root.parent == D/'Runtime' and re.fullmatch('p7wc-[0-9a-f]{8}-[0-9a-f]{12}-(s0|p[0-9])-01',root.name),
         'owned_private_control_runtime')
    need(root.name.startswith('p7wc-'+context['execution_root'][:8]+'-'), 'control_execution_root')
    records = {name:dict(path=str(root/name),size=row['bytes'],sha256=row['sha256'])
               for name,row in context['runtime_inventory'].items()}
    flags = dict(context['base_flags'],role='axon_engineering_native_gate',
        windows_backend_sha256=context['windows_backend']['sha256'],
        resolved_compiler_info_sha256=context['compiler_info']['sha256'],
        axon_supervisor_sha256=context['supervisor']['sha256'])
    value = dict(schema_version=2,windows_source_root=context['source_root'],source_closure=copy.deepcopy(context['source_closure']),
        executable=records[EXE],app_ini=records['NeuroModelerConsole.ini'],compiler=copy.deepcopy(context['compiler']),
        resolved_libraries=[records[name] for name in sorted(records,key=PureWindowsPath) if name.lower().endswith('.dll')],
        build_flags=flags,loaded_process_files=None,windows_backend=copy.deepcopy(context['windows_backend']),
        loader_environment=loader(loader_environment))
    value['runtime_identity'] = runtime_content_identity(value)
    value['runtime_fingerprint'] = digest_json(value['runtime_identity'])
    return value


def gate_binding(context, manifest, actual_inventory):
    identity(manifest)
    actual_inventory = inventory(actual_inventory)
    need(actual_inventory == context['runtime_inventory'], 'private_inventory_changed')
    root = win(manifest['executable']['path']).parent
    expected = prospective_gate(context,str(root),loader_environment=manifest['loader_environment'])
    # Exact schema/flags, keeping all original role-specific provenance.
    manifest_files(manifest,root,actual_inventory)
    normalized = copy.deepcopy(manifest)
    normalized['resolved_libraries'].sort(key=lambda row:win(row['path']))
    need(set(normalized) == set(expected) and normalized == expected, 'gate_not_exact_declared_projection')
    need(manifest['runtime_fingerprint'] != context['artifact_fingerprint'], 'different_roles_not_recorded')
    return dict(complete=True,artifact_fingerprint=context['artifact_fingerprint'],
        control_fingerprint=manifest['runtime_fingerprint'],private_runtime_directory=str(root),
        exact_relative_runtime_content_bound=True,source_compiler_backend_and_base_flags_bound=True,
        qt_conf_bound_by_inventory=True,loader_environment=copy.deepcopy(manifest['loader_environment']),
        loader_environment_identity_claimed=False,physical_file_rehash_required=True,
        native_execution_verified=False,scientific_P7_admitted=False)


def captured_files(context, manifest, actual_inventory, boundary, loaded):
    result = gate_binding(context,manifest,actual_inventory)
    root = win(manifest['executable']['path']).parent
    expected = {root/PureWindowsPath(name):row for name,row in context['runtime_inventory'].items()}
    declared_dll_names = {PureWindowsPath(name).name.casefold() for name in context['runtime_inventory'] if name.lower().endswith('.dll')}
    maps = []
    for rows in (boundary,loaded):
        need(type(rows) is list and 1 <= len(rows) <= 512, 'loaded_snapshot_roster')
        observed = {}
        for row in rows:
            path = win(row['path']);record = content(row)
            need(path not in observed, 'duplicate_loaded_path');observed[path] = record
            if path in expected:
                need(record == expected[path], 'loaded_declared_content_changed')
            elif path.is_relative_to(root) or path.name.casefold() in declared_dll_names:
                need(False, 'declared_dll_loaded_from_foreign_location')
            else:
                need(any(path.is_relative_to(PureWindowsPath('C:/Windows')/directory)
                         for directory in ('System32','SysWOW64','WinSxS')), 'undeclared_non_system_module')
        need(observed.get(root/EXE) == expected[root/EXE], 'captured_executable')
        maps.append(observed)
    need(all(maps[1].get(path) == record for path,record in maps[0].items()), 'boundary_not_retained')
    result.update(point_in_time_loaded_content_bound=True,boundary_files=len(maps[0]),loaded_files=len(maps[1]),
        declared_files_observed=sum(path in expected for path in maps[1]),
        declared_files_not_observed=sorted(str(path.relative_to(root)) for path in expected if path not in maps[1]),
        lifetime_loader_closure_attested=False,native_execution_verified=False)
    return result


def all_controls(context, controls):
    need(type(controls) is dict and set(controls) == set(CASES), 'exact_serial_plus_ten')
    results = {}
    directories = set();families = set()
    for case in CASES:
        row = controls[case]
        result = captured_files(context,row['manifest'],row['inventory'],row['boundary'],row['loaded'])
        directory = win(result['private_runtime_directory'])
        expected_suffix = '-s0-01' if case == 'serial_0' else '-p'+case.split('_')[1]+'-01'
        need(directory not in directories and directory.name.endswith(expected_suffix), 'distinct_correct_runtime_copy')
        directories.add(directory);families.add(directory.name.rsplit('-',2)[0]);results[case] = result
    need(len(families) == 1, 'one_control_runtime_family')
    need(len({r['control_fingerprint'] for r in results.values()}) == 1, 'one_control_runtime_content')
    return dict(complete=True,controls=results,actual_control_manifests_read=11,
        physical_file_rehash_required=True,lifecycle_and_independent_parity_still_required=True,
        native_execution_verified=False,scientific_P7_admitted=False)
