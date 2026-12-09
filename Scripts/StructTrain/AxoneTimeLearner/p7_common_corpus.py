"""One immutable compile-time P7 source/config namespace on all Windows peers.

No compiler or model is started. Closed parent admission and source/executable
admission remain separate requirements of the actual full-bound controller.
"""
import ast
import copy
import hashlib
from pathlib import Path, PureWindowsPath
import re
import shutil

MIB = 1024**2
GIB = 1024**3
PEERS = ['10.245.1.15', '10.245.1.14', '10.245.1.8']
BIN_BASE = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
SCOPES = [BIN_BASE+'P6', BIN_BASE+'P7']
COMPILER_FUNCTIONS = ('argv', 'resource_admission', 'ninja_tokens', 'ninja_value', 'link_inputs',
                      'compiler_environment', 'saved_compiler_environment', 'run_command', 'deploy_runtime_assets')


def need(value, reason):
    if not value:
        raise ValueError('P7_common_corpus_'+reason)


def specification(bin_commit, attempt='01'):
    need(type(bin_commit) is str and re.fullmatch('[0-9a-f]{40}', bin_commit), 'data_git_commit')
    need(type(attempt) is str and re.fullmatch('(?:0[1-9]|[1-9][0-9])', attempt), 'fresh_attempt_identifier')
    return dict(kind='axone_full_bound_P7_common_corpus', schema_version=1,
        bin_commit=bin_commit, attempt=attempt,
        directory=str(PureWindowsPath('C:/Projects')/('axp7-'+bin_commit[:12]+'-'+attempt)),
        peers=list(PEERS), corpus_scopes=list(SCOPES), maximum_source_bytes=512*MIB,
        minimum_free_source_disk_bytes=1536*MIB, source_code_and_configs_only=True,
        peer_copy_must_preserve_exact_inventory=True, peer_numeric_admission_still_required=True,
        compiler_execution_authorized=False, scientific_P7_admitted=False)


def plan(own, policy, selected, output):
    value = policy.get('common_corpus')
    if selected is None:
        need(value is None, 'legacy_build_cannot_opt_into_common_namespace')
        return dict(directory=Path(output)/'source', external_to_build_output=False, contract=None)
    need(value is not None, 'full_bound_build_requires_common_namespace')
    need(type(value) is dict and type(value.get('schema_version')) is int and value['schema_version'] == 1 and
         value == specification(own['bin_commit'], value.get('attempt')), 'exact_common_corpus_contract')
    need(all(type(value[key]) is bool for key in ('source_code_and_configs_only',
         'peer_copy_must_preserve_exact_inventory', 'peer_numeric_admission_still_required',
         'compiler_execution_authorized', 'scientific_P7_admitted')) and
         all(type(value[key]) is int for key in ('maximum_source_bytes', 'minimum_free_source_disk_bytes')),
         'typed_common_corpus_contract')
    need(selected.get('frozen_cpp_scope_reused') is True and selected.get('bin_commit') == own['bin_commit'] and
         policy.get('corpus_scopes') == SCOPES and 'retained_preparation' not in policy, 'full_fresh_source_scope')
    return dict(directory=Path(value['directory']), external_to_build_output=True, contract=copy.deepcopy(value))


def preflight(location):
    if not location['external_to_build_output']:
        return
    path = location['directory']; parent = path.parent
    need(not path.exists() and not path.is_symlink() and not path.is_junction(), 'fresh_common_directory')
    need(parent.is_dir() and not parent.is_symlink() and not parent.is_junction() and parent.resolve(strict=True) == parent,
         'real_projects_parent')
    need(shutil.disk_usage(parent).free >= location['contract']['minimum_free_source_disk_bytes'], 'source_disk_space')


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def inventory(location, root_files, bin_files):
    """Check every external source byte and reject additions before codegen/after list."""
    scope = location['directory']
    expected = dict(root_files)
    need(all(name.startswith('Tests/Integration/') for name in expected), 'root_source_scope')
    need(all(any(name.startswith(prefix+'/') for prefix in SCOPES) for name in bin_files), 'bin_source_scope')
    expected.update({'Bin/'+name: ref for name, ref in bin_files.items()})
    need(expected and all(type(ref['bytes']) is int and 0 <= ref['bytes'] <= MIB and
         re.fullmatch('[0-9a-f]{64}', ref['sha256']) for ref in expected.values()), 'source_inventory_records')
    total = sum(ref['bytes'] for ref in expected.values())
    need(total <= location['contract']['maximum_source_bytes'], 'source_bytes_exceed_declared_budget')
    actual = set()
    for path in scope.rglob('*'):
        need(not path.is_symlink() and not path.is_junction(), 'source_reparse_member')
        if path.is_file():
            name = path.relative_to(scope).as_posix()
            need(name in expected and record(path) == expected[name], 'source_member_changed_or_extra')
            actual.add(name)
        else:
            need(path.is_dir(), 'source_special_member')
    need(actual == set(expected), 'missing_source_member')
    return dict(kind='axone_common_P7_corpus_inventory', schema_version=1,
        directory=str(scope), source_files=len(expected), source_bytes=total,
        contract=copy.deepcopy(location['contract']), compiler_executed=False, scientific_P7_admitted=False)


def total_output_bytes(output, external_inventory):
    total = sum(path.stat().st_size for path in Path(output).rglob('*') if path.is_file())
    return total+(external_inventory['source_bytes'] if external_inventory is not None else 0)


def compiler_core_unchanged(current, accepted):
    """AST identity of accepted compiler/link execution, excluding the new source location."""
    def functions(raw):
        return {node.name: node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef)}
    left, right = functions(current), functions(accepted)
    for name in COMPILER_FUNCTIONS:
        need(name in left and name in right and ast.dump(left[name]) == ast.dump(right[name]), 'compiler_function_changed_'+name)
    def prefix(function):
        scopes = [node for node in ast.walk(function) if isinstance(node, ast.With) and any(
            isinstance(item.context_expr, ast.Call) and isinstance(item.context_expr.func, ast.Name) and
            item.context_expr.func.id == 'compiler_auxiliary_scope' for item in node.items)]
        need(len(scopes) == 1, 'one_compiler_auxiliary_scope')
        body = []
        for node in scopes[0].body:
            if isinstance(node, ast.With): break  # linked gtest listing is a separately qualified new mode.
            body.append(node)
        need(any(isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'linked'
             for target in node.targets) for node in body), 'complete_compile_link_prefix')
        return ast.dump(ast.Module(body=body, type_ignores=[]))
    need(prefix(left['build']) == prefix(right['build']), 'compiler_link_execution_prefix_changed')
    return dict(compiler_functions=len(COMPILER_FUNCTIONS), compile_link_execution_prefix_identical=True,
                full_builder_source_equivalence_claimed=False, compiler_executed=False)
