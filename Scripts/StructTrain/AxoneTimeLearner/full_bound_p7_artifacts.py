"""Read a naturally closed first full P7 build; construct its backend-bound manifest.

No compiler, executable invocation or Native claim. These metadata checks do
not replace actual1+10, peer numerical admission or scientific batch reading.
"""
import copy
from pathlib import PurePosixPath, PureWindowsPath
import re
import subprocess

import full_bound_p7_build as full

C = PureWindowsPath('C:/Projects/nmsdk-axone-control')
D = PureWindowsPath('E:/Nmsdk-AxoneTimeLearner-Data')
BUILD = D/'Reviews/full-bound-p7411-build-01'
OWNER = C/'full-bound-p7411-owner-01/result.json'
PROOF = BUILD/'verification.json'
JOB_IDENTITY = C/'full-bound-p7411-job-01/owned-process.json'
EXE = 'Test_PulseLib_StorageComponents.exe'


def check_compiler_response(arguments, text):
    """The accepted producer writes one list2cmdline line plus a final newline.

    A response file is not a process command line: CommandLineToArgvW retains
    the final newline as part of the last argument. Compare the producer's
    complete declared representation instead of reinterpreting that newline.
    """
    need(type(arguments) is list and len(arguments) > 1 and
         all(type(value) is str and '\n' not in value and '\r' not in value for value in arguments) and
         type(text) is str and text.replace('\r\n', '\n') == subprocess.list2cmdline(arguments[1:])+'\n',
         'compiler_response_representation_changed')
    return dict(complete=True, argument_count=len(arguments)-1, final_newline_checked=True,
                compiler_executed=False)


def need(value, reason):
    if not value:
        raise ValueError('full_bound_P7_artifacts_'+reason)


def ref(value, path, maximum=1024**2):
    return full.reference(value, path, maximum)


def source_readback_roles(proof):
    """New source436/432 evidence must be named and bound as its actual roles."""
    if 'derivative_route' not in proof:
        need(proof.get('actual_closed410_source_readback') is True and
             proof.get('actual_closed375_handoff_readback') is True, 'legacy_source_readback_roles')
        return
    import closed_p7_projection as source
    import bound_p7_authoring as authoring
    need(proof['derivative_route'] == full.CLOSED436_ROUTE and
         proof.get('source_authoring_route') == source.CLOSED434_ROUTE and
         proof.get('actual_closed_derivative_source_readback') is True and
         proof.get('actual_closed_catalogue_handoff_readback') is True and
         'actual_closed410_source_readback' not in proof and 'actual_closed375_handoff_readback' not in proof and
         proof.get('catalogue_publication') == authoring.CLOSED432_RECORD,
         'canonical_closed_source_readback_roles')
    ref(proof['source_derivative_publication'], full.CLOSED436)
    ref(proof['source_authoring_publication'], source.CLOSED434)


def closed_build(owner_record, identity_record, bound):
    """The real owner, exact proof and original worker identity must agree."""
    from closed_p7_projection import natural
    owner_ref = ref(owner_record, OWNER)
    owner = bound(owner_ref)
    need(owner.get('complete') is True and owner.get('finished') is True and
         owner.get('models_executed') is False and owner.get('scientific_P7_admitted') is False and
         natural(owner['owned_job']), 'naturally_closed_build_owner')
    proof_ref = ref(owner['verification'], PROOF)
    proof = bound(proof_ref)
    source_readback_roles(proof)
    identity_ref = ref(identity_record, JOB_IDENTITY)
    identity = bound(identity_ref)
    need(type(identity.get('creation_filetime')) is str and identity['creation_filetime'].isdigit() and
         type(identity.get('pid')) is int and identity['pid'] > 0 and
         owner['owned_job']['process_times']['creation_filetime'] == identity['creation_filetime'] and
         owner['owned_job']['job_name'] == identity['job_name'],
         'original_build_worker_identity')
    need(proof.get('kind') == 'axone_composite_native_test_extension_build' and
         all(proof.get(key) is True for key in ('complete', 'finished', 'base_sdk_unchanged',
         'base_build_inputs_unchanged', 'new_native_TU_compiled', 'new_executable_linked',
         'actual_full_bound_compile_completed', 'runtime_artifact_and_actual1plus10_still_required')) and
         all(proof.get(key) is False for key in ('models_executed', 'test_bodies_executed',
         'training_performed', 'calibration_performed', 'full_P7_accepted', 'scientific_P7_admitted')) and
         type(proof.get('model_calculate_calls')) is int and proof['model_calculate_calls'] == 0,
         'completed_full_bound_compile_without_model_bodies')
    need(proof['compiled_base_root'] == full.BASE_ROOT and
         proof['wrapper_producer_root'] == proof['root_commit'] and
         full.commit(proof['root_commit']) == proof['root_commit'] and
         full.commit(proof['bin_commit']) == proof['bin_commit'], 'explicit_build_origins')
    execution = proof['execution_source_identity']
    need(execution['execution_root'] == proof['root_commit'] and execution['bin_commit'] == proof['bin_commit'] and
         execution['compiled_base_root'] == full.BASE_ROOT and execution['compiled_library_links'] == full.LIBRARIES and
         execution['full_current_sdk_rebuilt'] is False, 'six_library_execution_identity')
    source = proof['compiled_test_source_origin']
    need(source['cpp_root_commit'] == '4bd84ca765e4967d3cc3cab9c016a2702af1ff8e' and
         source['cpp_tree_oid'] == '7be5429f03512cf3de779e35a6e3b6aa5f4e2719' and
         source['control_root_commit'] == proof['root_commit'] and source['bin_commit'] == proof['bin_commit'] and
         source['frozen_cpp_scope_reused'] is True, 'compiled_frozen373_tests_not_current_whole_tests')
    listed = proof['linked_bound_p7_inventory']
    need(listed['complete'] is True and listed['scientific_cases'] == 16740 and listed['control_cases'] == 11 and
         listed['total_cases'] == 16751 and listed['test_bodies_executed'] is False and
         listed['scientific_P7_admitted'] is False, 'all_full_bound_linked_ids')
    need(PureWindowsPath(proof['executable']['path']) == BUILD/'runtime'/EXE and
         type(proof['executable']['bytes']) is int and proof['executable']['bytes'] > 0 and
         re.fullmatch('[0-9a-f]{64}', proof['executable']['sha256']), 'original_build_executable')
    return dict(owner=owner_ref, proof=proof_ref, build=proof, worker_identity=copy.deepcopy(identity),
                records=[owner_ref, proof_ref, identity_ref], compiler_executed=False, scientific_P7_admitted=False)


def runtime_members(base_assets, actual, executable):
    """Exact copied DLL/startup roster, preserving each relative path."""
    need(type(base_assets) is dict and 3 <= len(base_assets) <= 130 and
         {'NeuroModelerConsole.ini', 'qt.conf'} <= set(base_assets) and
         any(PurePosixPath(name).name.lower() == 'qt5core.dll' for name in base_assets), 'base_asset_roster')
    for name in base_assets:
        need(type(name) is str and '\\' not in name and ':' not in name and
             all(part not in ('', '.', '..') for part in name.split('/')) and
             (name in ('NeuroModelerConsole.ini', 'qt.conf') or name.lower().endswith('.dll')), 'relative_runtime_asset')
    expected = dict(base_assets); need(EXE not in expected, 'source_assets_exclude_executable')
    expected[EXE] = executable
    need(actual == expected, 'runtime_added_missing_or_changed_member')
    return copy.deepcopy(expected)


def manifest(*, proof, execution_closure, executable, app_ini, compiler, libraries, backend,
             flags, auxiliary, loader_environment, identity, digest):
    """Bind backend before deriving identity/fingerprint, using the execution SDK."""
    need(execution_closure == proof['execution_source_identity']['execution_source_closure'] and
         execution_closure['root']['head'] == proof['root_commit'] and
         execution_closure['Bin']['head'] == proof['bin_commit'], 'execution_source_closure')
    need(executable['size'] == proof['executable']['bytes'] and executable['sha256'] == proof['executable']['sha256'] and
         PureWindowsPath(executable['path']) == BUILD/'runtime'/EXE, 'same_physical_executable')
    runtime = BUILD/'runtime'
    need(PureWindowsPath(app_ini['path']) == runtime/'NeuroModelerConsole.ini' and
         type(libraries) is list and 1 <= len(libraries) <= 128 and
         all(PureWindowsPath(row['path']).is_relative_to(runtime) and
             PureWindowsPath(row['path']).suffix.lower() == '.dll' for row in libraries) and
         set(auxiliary) == {'qt.conf'} and PureWindowsPath(auxiliary['qt.conf']['path']) == runtime/'qt.conf',
         'declared_runtime_records')
    sdk = PureWindowsPath('C:/Projects/nmsdk-axone-sdks')/proof['root_commit'][:8]
    need(PureWindowsPath(backend['path']) == sdk/'Scripts/StructTrain/TimeLearner/windows_process.py', 'execution_backend_path')
    updated = copy.deepcopy(flags)
    need(updated.get('windows_backend_sha256', backend['sha256']) == backend['sha256'], 'conflicting_backend_flag')
    updated.update(windows_backend_sha256=backend['sha256'], role='axon_full_bound_p7_scoped_extension',
        compiled_base_root=full.BASE_ROOT, compiled_cpp_root=proof['compiled_test_source_origin']['cpp_root_commit'],
        execution_root=proof['root_commit'], compiled_bin=proof['bin_commit'], full_current_sdk_rebuilt='false',
        common_corpus_directory=proof['materialized_source_directory'],
        qt_conf_sha256=auxiliary['qt.conf']['sha256'], scientific_P7_admitted='false')
    value = dict(schema_version=2, source_closure=copy.deepcopy(execution_closure), windows_source_root=str(sdk),
        executable=copy.deepcopy(executable), app_ini=copy.deepcopy(app_ini), compiler=copy.deepcopy(compiler),
        resolved_libraries=copy.deepcopy(libraries), loaded_process_files=None, windows_backend=copy.deepcopy(backend),
        runtime_auxiliary_files=copy.deepcopy(auxiliary), build_flags=updated,
        loader_environment=copy.deepcopy(loader_environment))
    value['runtime_identity'] = identity(value)
    value['runtime_fingerprint'] = digest(value['runtime_identity'])
    return value
