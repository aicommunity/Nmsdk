"""Qualify the finite432 route and read the complete actual310 request.

Reuse the accepted complete432 metadata package without rebuilding it. No
compiler, model, old suites, configuration matrix or controller is executed.
"""
import ast
import hashlib
import importlib.util
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'catalogue-route433-source-01'
BASE = C/'catalogue-handoff432-source-01'
OWNER = C/'catalogue-route433-owner-01'
OUT = D/'Reviews/catalogue-route433-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(BASE), str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref):
    assert record(ref['path']) == {k: ref[k] for k in ('bytes', 'sha256')}
    return read(ref['path'])


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']; assert record(path) == {k: package[k] for k in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name']; assert record(path) == {k: row[k] for k in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
        if path.suffix == '.py': ast.parse(path.read_bytes(), filename=str(path))
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_closed_catalogue_successor_route_qualification' and policy['schema_version'] == 1
    assert policy['expected_tests'] == 13 and not policy['compiler_allowed'] and not policy['models_allowed']
    assert policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=1800)
    owner = bound(policy['base432_owner']); proof = bound(policy['base432_proof'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and proof['complete']
    assert owner['worker_verification'] == {k: policy['base432_proof'][k] for k in ('bytes', 'sha256')}
    assert proof['global_parent_catalog_admitted'] and proof['original_and_derived_full_handoffs_complete']
    source = bound(policy['base432_source'])
    assert source['root_commit'] == policy['base432_producer'] and len(source['files']) == 512
    names = {'source.json', 'protocol.json'} | {r['name'] for r in source['files']+source['packs']}
    assert {p.name for p in BASE.iterdir()} == names
    for row in source['files']+source['packs']:
        assert Path(row['name']).name == row['name']
        assert record(BASE/row['name']) == {k: row[k] for k in ('bytes', 'sha256')}
    return own, policy


def production_delta(own, policy):
    """Use frozen OWN declaration, not an unrestricted current Scripts tree."""
    frozen = policy['frozen_execution_root']
    path = 'Scripts/StructTrain/AxoneTimeLearner/robustness_native_contract.py'
    raw = git(GIT, CACHE, 'show', frozen+':'+path)
    tree = ast.parse(raw)
    first, = [n for n in tree.body if isinstance(n, ast.Assign) and
              any(isinstance(t, ast.Name) and t.id == 'OWN' for t in n.targets)]
    assert isinstance(first.value, ast.ListComp) and len(first.value.generators) == 1
    names = ['Scripts/StructTrain/AxoneTimeLearner/'+ast.literal_eval(n)
             for n in first.value.generators[0].iter.elts]
    cpp = []
    for node in tree.body:
        if isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and node.target.id == 'OWN' and isinstance(node.value, ast.List):
            for item in node.value.elts:
                if isinstance(item, ast.Constant) and isinstance(item.value, str) and item.value.startswith('Tests/'):
                    cpp.append(item.value)
    assert len(cpp) == 9 and len(set(names)) == len(names) and len(names) >= 60
    expected = ['M\tScripts/StructTrain/AxoneTimeLearner/bound_p7_authoring.py']
    changed = git(GIT, CACHE, 'diff', '--name-status', frozen, own['root_commit'], '--', *(names+cpp)).decode().splitlines()
    assert changed == expected, changed
    timeline_tree = git(GIT, CACHE, 'rev-parse', frozen+':Scripts/StructTrain/TimeLearner').decode().strip()
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Scripts/StructTrain/TimeLearner').decode().strip() == timeline_tree
    records = {}
    for name in names+cpp:
        old = git(GIT, CACHE, 'show', frozen+':'+name)
        new = git(GIT, CACHE, 'show', own['root_commit']+':'+name)
        if name != expected[0].split('\t')[1]: assert old == new
        records[name] = dict(previous=dict(bytes=len(old), sha256=hashlib.sha256(old).hexdigest()),
            current=dict(bytes=len(new), sha256=hashlib.sha256(new).hexdigest()))
    # These functions still perform exactly the same full request and archive checks.
    path = 'Scripts/StructTrain/AxoneTimeLearner/bound_p7_authoring.py'
    def definitions(raw):
        return {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef)}
    old, new = (definitions(git(GIT, CACHE, 'show', commit+':'+path)) for commit in (frozen, own['root_commit']))
    unchanged = ('need', 'record', 'read_reference', 'open_catalogue', 'same_bindings', 'bind_request', 'unchanged')
    assert all(old[name] == new[name] for name in unchanged)
    result = dict(complete=True, frozen_execution_root=frozen, current_root=own['root_commit'],
        declared_python_files=len(names), declared_cpp_files=len(cpp), changed_production_paths=expected,
        unchanged_full_admission_functions=list(unchanged), records=records,
        unchanged_TimeLearner_scripts_tree=timeline_tree,
        entire_Scripts_trees_claimed_equal=False, models_executed=False)
    save(OUT/'qualified-production-delta.json', result)
    return result


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, models_executed=False, old_source_suites_repeated=False,
        scientific_P7_admitted=False, actual_authoring_or_native_registered=False)
    try:
        own, policy = declaration(); before = source_closure(SDK)
        assert before['root']['head'] == policy['compiled_base_root']
        assert all(before[name]['head'] == commit for name, commit in policy['compiled_submodule_heads'].items())
        delta = production_delta(own, policy)
        authoring = load('bound_p7_authoring', OWN/'bound_p7_authoring.py')
        tests = load('test_closed_catalogue_route', OWN/'test_closed_catalogue_route.py')
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.ClosedCatalogueRouteTests)
        with (OUT/'source-tests.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        state['source_tests'] = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        assert state['source_tests'] == dict(tests_run=13, failures=0, errors=0, skipped=0)
        sealer = load('route433_archive', BASE/'Seal-Server15Attempt.py')
        gate = authoring.open_catalogue(authoring.CLOSED432_RECORD, D, sealer)
        request = gate['request']; assert len(request['parents']) == gate['reference']['parent_count'] == 310
        assert request['accounted_publication_record'] == authoring.CLOSED432_RECORD
        assert gate['reference']['complete_numeric_parent_count'] == 300 and gate['reference']['partial_numeric_parent_count'] == 10
        assert gate['reference']['p6_full_numeric_completion'] is False
        assert len({r['model_id'] for r in request['parents']}) == 310
        authoring.unchanged(gate)
        save(OUT/'actual-parent-request.json', request)
        base_policy = read(BASE/'protocol.json'); failed = bound(base_policy['original375']['owner'])
        assert failed['finished'] and failed['complete'] is False and not authoring.PUBLICATION.exists()
        assert source_closure(SDK) == before
        state.update(complete=True, producer_root=own['root_commit'], compiled_sdk_unchanged=True,
            actual_closed432_metadata_handoff=True, parent_count=310, partial_numeric_parent_count=10,
            original375_still_negative_without_final_marker=True, all_scientific_parent_rows_preserved=True,
            actual_parent_request=dict(path=str(OUT/'actual-parent-request.json'), **record(OUT/'actual-parent-request.json')),
            production_delta=dict(path=str(OUT/'qualified-production-delta.json'), **record(OUT/'qualified-production-delta.json')),
            unchanged_declared_cpp_files=delta['declared_cpp_files'], unchanged_other_declared_python_files=delta['declared_python_files']-1,
            entire_Scripts_trees_claimed_equal=False)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                output=C/'catalogue-route433-job-01', **read(OWN/'protocol.json')['limits']) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
