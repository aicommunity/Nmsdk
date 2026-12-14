"""Qualify closed-source orchestration only; no derivative, compiler or model."""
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
OWN = C/'closed-projection410-qualification-source-01'
OWNER = C/'closed-projection410-qualification-owner-01'
OUT = D/'Reviews/closed-projection410-qualification-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN), str(SDK)]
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


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, models_executed=False,
                 scientific_P7_admitted=False, actual_derivative_controller_registered=False)
    try:
        own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
        for package in own['packs']:
            path = OWN/package['name']; assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
            with path.open('rb') as stream:
                result = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                    stdin=stream, capture_output=True, creationflags=0x08000000)
            assert result.returncode == 0, result.stderr.decode(errors='replace')
        for row in own['files']:
            path = OWN/row['name']; assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
            assert path.read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
            if path.suffix == '.py': ast.parse(path.read_bytes(), filename=str(path))
        assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
        assert record(OWN/'protocol.json') == own['policy_record']
        assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
        policy = read(OWN/'protocol.json')
        assert policy['kind'] == 'axone_closed_full_P7_projection_qualification' and policy['schema_version'] == 1
        assert policy['expected_tests'] == 15 and not policy['compiler_allowed'] and not policy['models_allowed']
        assert policy['limits'] == dict(memory_bytes=512*1024**2, maximum_processes=16, maximum_wall_seconds=600)
        before = source_closure(SDK)
        closed = load('closed_p7_projection', OWN/'closed_p7_projection.py')
        tests = load('closed410_new_tests', OWN/'test_closed_p7_projection.py')
        suite = unittest.defaultTestLoader.loadTestsFromModule(tests)
        with (OUT/'tests.stderr.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        counts = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        state['source_tests'] = counts
        assert counts == dict(tests_run=15, failures=0, errors=0, skipped=0)
        # A genuine final marker is checked only if present; never read its projection in qualification.
        marker = Path(str(closed.PUBLICATION))
        if marker.is_file():
            from bound_p7_authoring import read_reference
            closed.closed_authoring(dict(path=str(marker), **record(marker)), read_reference)
            state['original407_final_marker_present'] = True
        else:
            def absent(ref):
                assert ref['path'] == str(marker) and not marker.exists()
                raise FileNotFoundError(marker)
            try: closed.closed_authoring(dict(path=str(marker), bytes=1, sha256='0'*64), absent)
            except FileNotFoundError: pass
            else: raise AssertionError('unfinished407_not_refused')
            state['original407_final_marker_present'] = False
        assert source_closure(SDK) == before
        trees = {name: git(GIT, CACHE, 'rev-parse', own['root_commit']+':'+name).decode().strip()
                 for name in ('Scripts/StructTrain/AxoneTimeLearner', 'Scripts/StructTrain/TimeLearner')}
        state.update(complete=True, producer_root=own['root_commit'], compiled_sdk_unchanged=True,
            original407_final_marker_checked_without_projection_read=True,
            qualified_snapshot_trees=trees, full_cardinality_fixture_members=35601,
            fixture_source_is_not_scientific_configuration=True, no_old_suites_repeated=True,
            actual_projection_generated=False, actual_derivative_generated=False)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'closed-projection410-qualification-job-01', memory_bytes=512*1024**2,
                         maximum_processes=16, maximum_wall_seconds=600) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
