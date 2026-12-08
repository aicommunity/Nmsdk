"""Qualify the complete P7 authoring join on .15, without compiler or models."""
import ast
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
OLD = C/'postcal-binding367-source-01'
SOURCE = OLD/'source'
OWN = C/'bound-p7-authoring406-source-03'
OWNER = C/'bound-p7-authoring406-owner-03'
OUT = D/'Reviews/bound-p7-authoring406-03'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN), str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'), str(SOURCE), str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def declaration():
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']
        assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                                  stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name']
        assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
        if path.suffix == '.py': ast.parse(path.read_bytes(), filename=str(path))
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_bound_p7_authoring_qualification' and policy['schema_version'] == 1
    assert policy['expected_tests'] == 18 and policy['full_projection_fixture_tasks'] == 16740
    assert policy['models_allowed'] is False and policy['compiler_allowed'] is False
    assert policy['limits'] == dict(memory_bytes=1024**3, maximum_processes=16, maximum_wall_seconds=900)
    previous = read(OLD/'source.json')
    assert previous['root_commit'] == '0876b31443b08f9822a10947f12544d60a5326d1'
    for row in previous['files']+previous['bin_files']:
        if row['name'].startswith('source/'):
            assert record(OLD/row['name']) == {key: row[key] for key in ('bytes', 'sha256')}
    return own, policy


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, models_executed=False, compiler_executed=False,
                 full310_real_parent_configs_generated=False, scientific_P7_admitted=False)
    try:
        own, policy = declaration()
        before = source_closure(SDK)
        os.environ['AXONE_READER_SOURCE_ROOT'] = str(SOURCE)
        os.environ['AXONE_AUTHORING_CODE_ROOT'] = str(OWN)
        # Auxiliary fixture imports prepend their old source directory. Pin the
        # intended production dependency graph before any fixture is imported.
        for name in ('main_evaluation_lineage', 'main_canonical_phase', 'distributed_main_completion',
                     'retained_p7_parent', 'retained_postcal_p7_parent', 'bind_robustness_batches',
                     'accounted_parent_catalog', 'accounted_parent_publication', 'robustness_batches',
                     'robustness_execution_plan', 'robustness_window_reader', 'robustness_batch_reader',
                     'robustness_native_contract', 'robustness_runtime_projection', 'robustness_group_plan',
                     'robustness_window_control', 'bound_p7_authoring'):
            path = OWN/(name+'.py')
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
        import bound_p7_authoring as authoring
        import test_bound_p7_authoring as tests
        assert Path(authoring.__file__).parent == OWN
        old = C/'bound-p7-authoring406-source-02'
        old_owner = read(C/'bound-p7-authoring406-owner-02/result.json')
        old_proof = read(D/'Reviews/bound-p7-authoring406-02/verification.json')
        prior_job = old_owner['owned_job']
        assert prior_job['execution'] == 'process_error' and prior_job['returncode'] == 1 and prior_job['validity'] == 'valid'
        assert prior_job['all_processes_closed'] and not prior_job['descendants_terminated']
        assert record(D/'Reviews/bound-p7-authoring406-02/verification.json') == {
            key: old_owner['verification'][key] for key in ('bytes', 'sha256')}
        assert read(old/'source.json')['root_commit'] == '2b057e2f1d3cd2f6e4511e4c0840c267695cf0ce'
        assert old_proof['source_tests'] == dict(tests_run=18, failures=1, errors=1, skipped=0)
        for name in ('bound_p7_authoring.py', 'robustness_runtime_projection.py', 'robustness_native_contract.py',
                     'test_bound_p7_authoring.py'):
            assert record(OWN/name) == record(old/name)
        affected = [name for name in unittest.defaultTestLoader.getTestCaseNames(tests.BoundP7Authoring)
                    if name.startswith(('test_12_', 'test_13_', 'test_14_', 'test_15_'))]
        assert len(affected) == 4
        suite = unittest.TestSuite(tests.BoundP7Authoring(name) for name in affected)
        with (OUT/'tests.stderr.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        counts = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        state['source_tests'] = counts
        assert counts == dict(tests_run=4, failures=0, errors=0, skipped=0)
        state.update(qualified_test_cases=18, retained_unaffected_tests=14, affected_dependency_tests_repeated=4,
                     original_source_tests=old_proof['source_tests'], production_and_test_modules_unchanged=True)
        # A real absence cannot be upgraded by a successful synthetic join.
        present = authoring.PUBLICATION.is_file()
        state['actual375_publication_present'] = present
        if not present:
            try:
                authoring.publication_documents(dict(path=str(authoring.PUBLICATION), bytes=1, sha256='0'*64))
            except ValueError as error:
                assert 'bounded_regular_file' in str(error)
                state['actual_missing375_refused_before_archive_access'] = True
            else:
                raise AssertionError('missing original publication was accepted')
        assert source_closure(SDK) == before
        state.update(complete=True, producer_root=own['root_commit'], compiled_sdk_unchanged=True,
                     private_full_projection_tasks=16740, private_group_count=1674,
                     actual_p7_native_executed=False, source_fixtures_are_model_results=False)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(complete=False, models_executed=False, scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'bound-p7-authoring406-job-03', memory_bytes=1024**3,
                         maximum_processes=16, maximum_wall_seconds=900) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
