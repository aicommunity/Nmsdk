"""Qualify finite436 build/artifact routes, retaining every numerical guard."""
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
OWN = C/'closed-p7-build437-source-01'
BASE = C/'catalogue-handoff432-source-01'
OWNER = C/'closed-p7-build437-owner-01'
OUT = D/'Reviews/closed-p7-build437-01'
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
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and type(job['returncode']) is int and
            job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref):
    assert record(ref['path']) == {k: ref[k] for k in ('bytes', 'sha256')}
    return read(ref['path'])


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    packet = own['packet_verification']; assert record(OWN/packet['name']) == {k: packet[k] for k in ('bytes', 'sha256')}
    transport = read(OWN/packet['name'])
    assert transport['complete'] and not transport['project_code_or_tests_executed']
    assert not transport['builds_or_models_executed']
    assert {(r['repository_path'], r['commit']) for r in transport['checks']} == {
        ('', own['root_commit']), ('Bin', own['bin_commit']), ('', own['base_root']),
        ('', own['frozen_execution_root'])}
    assert all(r['all_selected_objects_present'] and not r['alternates_or_remotes_used'] for r in transport['checks'])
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
    for name, workspace in (('protocol.json', own['policy_workspace_path']),
                            ('legacy-compute-predecessor.json', own['predecessor_workspace_path'])):
        assert record(OWN/name) == own['policy_record' if name == 'protocol.json' else 'predecessor_record']
        assert (OWN/name).read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+workspace)
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_closed_P7_build_artifact_successor_qualification'
    assert policy['schema_version'] == 1 and policy['expected_tests'] == 22
    assert not policy['compiler_allowed'] and not policy['models_allowed'] and not policy['old_source_suites_repeated']
    assert policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=1800)
    owner = bound(policy['base432_owner']); proof = bound(policy['base432_proof'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and proof['complete']
    source = bound(policy['base432_source']); assert len(source['files']) == 512
    assert source['root_commit'] == policy['base432_producer']
    assert {p.name for p in BASE.iterdir()} == {'source.json', 'protocol.json'} | {r['name'] for r in source['files']+source['packs']}
    for row in source['files']+source['packs']:
        assert Path(row['name']).name == row['name'] and record(BASE/row['name']) == {k: row[k] for k in ('bytes', 'sha256')}
    return own, policy


def production_delta(own, policy):
    baseline = own['base_root']
    prefix = 'Scripts/StructTrain/AxoneTimeLearner/'
    accepted = policy['accepted435']
    owner, proof = bound(accepted['owner']), bound(accepted['proof'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and proof['complete']
    assert owner['verification'] == accepted['proof']
    assert proof['source_tests'] == dict(tests_run=20, failures=0, errors=0, skipped=0)
    assert proof['actual_closed432_compute_handoff'] and proof['parent_count'] == 310
    previous_delta = bound(proof['production_delta']); assert previous_delta['complete']
    assert previous_delta['current_root'] == accepted['producer_root']
    names = sorted(previous_delta['records']); assert len(names) == 77
    records = {}
    for name in names:
        new = git(GIT, CACHE, 'show', own['root_commit']+':'+name)
        actual = dict(bytes=len(new), sha256=hashlib.sha256(new).hexdigest())
        assert actual == previous_delta['records'][name]['current']
        records[name] = actual
    def functions(raw):
        return {n.name: n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef)}
    def dump(node): return ast.dump(node, include_attributes=False)
    retained = {}
    for short in ('full_bound_p7_build.py', 'full_bound_p7_artifacts.py'):
        path = prefix+short
        old, new = (functions(git(GIT, CACHE, 'show', commit+':'+path)) for commit in (baseline, own['root_commit']))
        changed = {'closed_derivative', 'admitted_data'} if short == 'full_bound_p7_build.py' else {'closed_build'}
        unchanged = sorted(set(old)-changed)
        assert all(dump(old[name]) == dump(new[name]) for name in unchanged)
        retained[short] = unchanged
        if short == 'full_bound_p7_build.py':
            old['closed_derivative'].name = '_legacy_closed_derivative'
            assert dump(old['closed_derivative']) == dump(new['_legacy_closed_derivative'])
            left = [dump(n) for n in old['admitted_data'].body if isinstance(n, ast.For)]
            right = [dump(n) for n in new['admitted_data'].body if isinstance(n, ast.For)]
            assert left == right and len(left) == 2
        else:
            target = new['closed_build']
            target.body = [n for n in target.body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and
                           isinstance(n.value.func, ast.Name) and n.value.func.id == 'source_readback_roles')]
            for node in ast.walk(old['closed_build']):
                if isinstance(node, ast.Tuple):
                    node.elts = [v for v in node.elts if not (isinstance(v, ast.Constant) and
                                 v.value in ('actual_closed410_source_readback', 'actual_closed375_handoff_readback'))]
            assert dump(old['closed_build']) == dump(target)
    timeline = previous_delta['unchanged_TimeLearner_scripts_tree']
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Scripts/StructTrain/TimeLearner').decode().strip() == timeline
    result = dict(complete=True, current_root=own['root_commit'], previous_source_root=baseline,
        unchanged_prior435_dependency_records=77, records=records,
        unchanged_declared_cpp_files=9, unchanged_declared_python_files=67,
        unchanged_function_bodies=retained, legacy410_function_body_retained=True,
        full35602_byte_and_oid_loops_retained=True, physical_artifact_admission_body_retained=True,
        unchanged_TimeLearner_scripts_tree=timeline,
        entire_Scripts_trees_claimed_equal=False, models_executed=False)
    save(OUT/'qualified-production-delta.json', result)
    return result


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, models_executed=False,
        old_source_suites_repeated=False, scientific_P7_admitted=False,
        actual436_closed_projection_admitted=False, actual_build_or_native_registered=False)
    try:
        own, policy = declaration(); before = source_closure(SDK)
        assert before['root']['head'] == policy['compiled_base_root']
        assert all(before[name]['head'] == commit for name, commit in policy['compiled_submodule_heads'].items())
        delta = production_delta(own, policy)
        tests = load('test_closed_p7_build_successor', OWN/'test_closed_p7_build_successor.py')
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.ClosedP7BuildSuccessorTests)
        with (OUT/'source-tests.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        state['source_tests'] = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        assert state['source_tests'] == dict(tests_run=22, failures=0, errors=0, skipped=0)
        assert source_closure(SDK) == before
        state.update(complete=True, producer_root=own['root_commit'], compiled_sdk_unchanged=True,
            full_cardinality_private_metadata_members=35602, private_fixture_is_not_scientific_configuration=True,
            p6_full_numeric_completion=False, legacy410_and_physical_artifact_guards_retained=True,
            production_delta=dict(path=str(OUT/'qualified-production-delta.json'), **record(OUT/'qualified-production-delta.json')),
            unchanged_declared_cpp_files=delta['unchanged_declared_cpp_files'], unchanged_declared_python_files=67,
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
                output=C/'closed-p7-build437-job-01', **read(OWN/'protocol.json')['limits']) as owned:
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
