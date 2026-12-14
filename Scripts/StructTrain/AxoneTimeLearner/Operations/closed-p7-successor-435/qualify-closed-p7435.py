"""Qualify successor metadata; real432 readback, no repeated model or old suite."""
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
OWN = C/'closed-p7-successor435-source-01'
BASE = C/'catalogue-handoff432-source-01'
OWNER = C/'closed-p7-successor435-owner-01'
OUT = D/'Reviews/closed-p7-successor435-01'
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
    assert policy['kind'] == 'axone_closed_P7_compute_projection_successor_qualification'
    assert policy['schema_version'] == 1 and policy['expected_tests'] == 20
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
    frozen, baseline = policy['frozen_execution_root'], own['base_root']
    prefix = 'Scripts/StructTrain/AxoneTimeLearner/'
    path = prefix+'robustness_native_contract.py'
    tree = ast.parse(git(GIT, CACHE, 'show', frozen+':'+path))
    first, = [n for n in tree.body if isinstance(n, ast.Assign) and
              any(isinstance(t, ast.Name) and t.id == 'OWN' for t in n.targets)]
    names = [prefix+ast.literal_eval(n) for n in first.value.generators[0].iter.elts]
    cpp = [ast.literal_eval(item) for n in tree.body if isinstance(n, ast.AugAssign) and
           isinstance(n.target, ast.Name) and n.target.id == 'OWN' and isinstance(n.value, ast.List)
           for item in n.value.elts if isinstance(item, ast.Constant) and isinstance(item.value, str) and item.value.startswith('Tests/')]
    assert len(names) == 67 and len(cpp) == 9
    expected = ['M\t'+prefix+'accounted_compute_handoff.py', 'M\t'+prefix+'bound_p7_authoring.py']
    changes = git(GIT, CACHE, 'diff', '--name-status', frozen, own['root_commit'], '--', *(names+cpp)).decode().splitlines()
    assert changes == expected, changes
    declared = {r['workspace_path']: r for r in own['files']}
    assert all(name in declared for name in names+[prefix+'closed_p7_projection.py'])
    records = {}
    for name in names+cpp+[prefix+'closed_p7_projection.py']:
        old = git(GIT, CACHE, 'show', (baseline if name.endswith('/closed_p7_projection.py') else frozen)+':'+name)
        new = git(GIT, CACHE, 'show', own['root_commit']+':'+name)
        if name in cpp or (name in names and name not in {line.split('\t')[1] for line in expected}): assert old == new
        records[name] = dict(previous=dict(bytes=len(old), sha256=hashlib.sha256(old).hexdigest()),
            current=dict(bytes=len(new), sha256=hashlib.sha256(new).hexdigest()))
    def functions(raw):
        nodes = [n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef)]
        for node in nodes:
            if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str):
                node.body = node.body[1:]
        return {n.name: ast.dump(n, include_attributes=False) for n in nodes}
    retained = {}
    for short, unchanged in (
        ('accounted_compute_handoff.py', ('need', 'declaration', 'readback', 'changed', 'rebind_metadata')),
        ('closed_p7_projection.py', ('need', 'reference', 'natural', 'member'))):
        path = prefix+short
        old, new = (functions(git(GIT, CACHE, 'show', commit+':'+path)) for commit in (baseline, own['root_commit']))
        assert all(old[name] == new[name] for name in unchanged)
        retained[short] = list(unchanged)
    timeline = git(GIT, CACHE, 'rev-parse', frozen+':Scripts/StructTrain/TimeLearner').decode().strip()
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Scripts/StructTrain/TimeLearner').decode().strip() == timeline
    result = dict(complete=True, current_root=own['root_commit'], previous_source_root=baseline,
        frozen_execution_root=frozen, changed_declared_dependencies=changes, records=records,
        unchanged_declared_cpp_files=9, unchanged_declared_python_files=65,
        unchanged_function_bodies=retained, unchanged_TimeLearner_scripts_tree=timeline,
        entire_Scripts_trees_claimed_equal=False, models_executed=False)
    save(OUT/'qualified-production-delta.json', result)
    return result


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, models_executed=False,
        old_source_suites_repeated=False, scientific_P7_admitted=False,
        actual434_closed_projection_admitted=False, actual_derivative_or_native_registered=False)
    try:
        own, policy = declaration(); before = source_closure(SDK)
        assert before['root']['head'] == policy['compiled_base_root']
        assert all(before[name]['head'] == commit for name, commit in policy['compiled_submodule_heads'].items())
        delta = production_delta(own, policy)
        os.environ['AXONE_SUCCESSOR_PREDECESSOR'] = str(OWN/'legacy-compute-predecessor.json')
        tests = load('test_closed_p7_successor', OWN/'test_closed_p7_successor.py')
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.ClosedP7SuccessorTests)
        with (OUT/'source-tests.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        state['source_tests'] = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        assert state['source_tests'] == dict(tests_run=20, failures=0, errors=0, skipped=0)
        import accounted_compute_handoff as handoff
        import bound_p7_authoring as authoring
        documents = authoring.publication_documents(authoring.CLOSED432_RECORD)
        specification = handoff.declaration(read(OWN/'legacy-compute-predecessor.json'), documents['reference'], authoring.CLOSED432_RECORD)
        sealer = load('successor435_archive', BASE/'Seal-Server15Attempt.py')
        actual = handoff.readback(D, specification, sealer)
        assert actual['parent_count'] == 310 and actual['complete_numeric_parent_count'] == 300
        assert actual['partial_numeric_parent_count'] == 10 and actual['p6_full_numeric_completion'] is False
        observation = dict(P4_terminal_readback=actual); assert handoff.changed(observation) is None
        save(OUT/'actual-compute-predecessor.json', specification)
        save(OUT/'actual-compute-handoff.json', actual)
        assert source_closure(SDK) == before
        state.update(complete=True, producer_root=own['root_commit'], compiled_sdk_unchanged=True,
            actual_closed432_compute_handoff=True, parent_count=310, partial_numeric_parent_count=10,
            p6_full_numeric_completion=False, changed_boundary_records_checked=len(actual['boundary_records']),
            actual_predecessor=dict(path=str(OUT/'actual-compute-predecessor.json'), **record(OUT/'actual-compute-predecessor.json')),
            actual_handoff=dict(path=str(OUT/'actual-compute-handoff.json'), **record(OUT/'actual-compute-handoff.json')),
            production_delta=dict(path=str(OUT/'qualified-production-delta.json'), **record(OUT/'qualified-production-delta.json')),
            unchanged_declared_cpp_files=delta['unchanged_declared_cpp_files'], unchanged_other_declared_python_files=65,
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
                output=C/'closed-p7-successor435-job-01', **read(OWN/'protocol.json')['limits']) as owned:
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
