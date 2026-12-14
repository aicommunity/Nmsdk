"""Admit only repaired full build02 with separate wrapper and execution roots.

The legacy guard, response parsing, runtime roster and backend construction
remain available unchanged in full_bound_p7_artifacts. This finite successor
uses the original physical guard with the explicit repaired provenance join.
"""
import copy
from pathlib import PureWindowsPath
import re

import full_bound_p7_build as full
from full_bound_p7_artifacts import (check_compiler_response,need,ref,runtime_members,source_readback_roles)

C=PureWindowsPath('C:/Projects/nmsdk-axone-control')
D=PureWindowsPath('E:/Nmsdk-AxoneTimeLearner-Data')
BUILD=D/'Reviews/full-bound-p7411-build-02'
OWNER=C/'full-bound-p7411-owner-02/result.json'
PROOF=BUILD/'verification.json'
JOB_IDENTITY=C/'full-bound-p7411-job-02/owned-process.json'
EXE='Test_PulseLib_StorageComponents.exe'
EXECUTION=dict(root_commit='4683d09e347a2fcbfe3e8cdf60458204e24365ba',
               bin_commit='fade7f5a20c4a4639faeb7018530a42a3926343a')
WRAPPER=dict(root_commit='456b72ac5483b8de6fdb611e1ca1f7e5ffcc5628',
             bin_commit='ebb02fdbd814760a3fa1f0bd7e7a9f22d91e2584')
DESCRIPTOR=dict(path=str(C/'full-bound-p7411-source-04/source.json'),bytes=6208,
                sha256='c6051ac9c17d71b0219558a396ca0cd01e100b70950d1b3506d7fa75ca5c24f7')
SDK_PROOF=dict(path=str(D/'Reviews/p7-sdk448-03/verification.json'),bytes=7026,
               sha256='fc5ae73b04d4bdcf0b48724005426c2a0c4d59111178581597594306c2956754')


def wrapper_origins(proof,bound):
    need(proof.get('derivative_route')==full.CLOSED436_ROUTE,'repaired_canonical_source_route')
    need({key:proof.get(key) for key in EXECUTION}==EXECUTION and
         proof.get('execution_source')==EXECUTION and
         proof.get('wrapper_producer_root')==WRAPPER['root_commit'] and
         proof.get('wrapper_producer_bin')==WRAPPER['bin_commit'], 'repaired_exact_source_pairs')
    descriptor_ref=ref(proof.get('wrapper_source_descriptor'),C/'full-bound-p7411-source-04/source.json')
    need(descriptor_ref==DESCRIPTOR,'repaired_descriptor_bytes')
    descriptor=bound(descriptor_ref)
    need(descriptor.get('kind')=='axone_full_P7_closed_SDK_build_repair449_source' and
         descriptor.get('schema_version')==1 and
         {key:descriptor.get(key) for key in WRAPPER}==WRAPPER and
         descriptor.get('execution_source')==EXECUTION and
         descriptor.get('entry_record')==proof.get('wrapper_record') and
         descriptor.get('workspace_path')=='Scripts/StructTrain/AxoneTimeLearner/Operations/p7-first448/build-full-p7448.py',
         'repaired_declared_wrapper_source')
    need(type(proof.get('actual_execution_sdk_records')) is list and
         len(proof['actual_execution_sdk_records'])==4 and SDK_PROOF in proof['actual_execution_sdk_records'],
         'repaired_closed_sdk_binding')
    return True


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
         wrapper_origins(proof, bound) and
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
        qt_conf_sha256=auxiliary['qt.conf']['sha256'], scientific_P7_admitted='false',
        build_wrapper_root=proof['wrapper_producer_root'],build_wrapper_bin=proof['wrapper_producer_bin'])
    value = dict(schema_version=2, source_closure=copy.deepcopy(execution_closure), windows_source_root=str(sdk),
        executable=copy.deepcopy(executable), app_ini=copy.deepcopy(app_ini), compiler=copy.deepcopy(compiler),
        resolved_libraries=copy.deepcopy(libraries), loaded_process_files=None, windows_backend=copy.deepcopy(backend),
        runtime_auxiliary_files=copy.deepcopy(auxiliary), build_flags=updated,
        loader_environment=copy.deepcopy(loader_environment))
    value['runtime_identity'] = identity(value)
    value['runtime_fingerprint'] = digest(value['runtime_identity'])
    return value
