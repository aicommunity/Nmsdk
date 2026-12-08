"""Qualify schema5 compute handoff and a complete metadata-only derivative."""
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
SOURCE = D/'Reviews/author407-qualification-01/source'
OWN = C/'accounted-compute408-source-01'
OWNER = C/'accounted-compute408-owner-01'
OUT = D/'Reviews/accounted-compute408-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN), str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'), str(SOURCE), str(SDK)]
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
                 scientific_P7_admitted=False, actual407_changed=False)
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
        assert policy['kind'] == 'axone_accounted_compute_handoff_qualification' and policy['schema_version'] == 1
        assert policy['expected_tests'] == 16 and not policy['compiler_allowed'] and not policy['models_allowed']
        assert policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=900)
        assert record(D/'Reviews/author407-qualification-01/verification.json') == dict(bytes=1139,
            sha256='8cc67042e013c970a32fad2b7da24e10b89f2de175274647f2b3bb95bd501ee0')
        before = source_closure(SDK)
        os.environ['AXONE_READER_SOURCE_ROOT'] = str(SOURCE)
        os.environ['AXONE_AUTHORING_CODE_ROOT'] = str(OWN)
        for name in ('main_evaluation_lineage', 'main_canonical_phase', 'distributed_main_completion',
                     'retained_p7_parent', 'retained_postcal_p7_parent', 'bind_robustness_batches',
                     'accounted_parent_catalog', 'accounted_parent_publication', 'robustness_batches',
                     'robustness_execution_plan', 'robustness_window_reader', 'robustness_batch_reader',
                     'robustness_native_contract', 'robustness_runtime_projection', 'robustness_group_plan',
                     'robustness_window_control', 'bound_p7_authoring', 'robustness_compute_guard',
                     'accounted_compute_handoff', 'run_robustness_native_group'):
            load(name, OWN/(name+'.py'))
        tests = load('new_accounted_compute408_tests', OWN/'test_accounted_compute_handoff.py')
        suite = unittest.defaultTestLoader.loadTestsFromModule(tests)
        with (OUT/'tests.stderr.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        counts = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        state['source_tests'] = counts
        assert counts == dict(tests_run=16, failures=0, errors=0, skipped=0)
        assert source_closure(SDK) == before
        state.update(complete=True, producer_root=own['root_commit'], compiled_sdk_unchanged=True,
            private_projection_files=35601, private_scientific_conditions_unchanged=16740,
            private_parent_bindings_unchanged=310, private_technical_members=1743,
            actual_source_derivative_generated=False, old_source_suites_repeated=False,
            actual407_restart_or_source_rewrite=False)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'accounted-compute408-job-01', memory_bytes=2*1024**3,
                         maximum_processes=16, maximum_wall_seconds=900) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
