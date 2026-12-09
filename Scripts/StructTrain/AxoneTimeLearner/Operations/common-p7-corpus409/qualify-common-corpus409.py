"""Qualify portable P7 corpus location without preparing its real namespace."""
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
OWN = C/'common-corpus409-source-01'
OWNER = C/'common-corpus409-owner-01'
OUT = D/'Reviews/common-corpus409-01'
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
                 scientific_P7_admitted=False, actual_common_corpus_directory_created=False)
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
        assert policy['kind'] == 'axone_common_P7_corpus_qualification' and policy['schema_version'] == 1
        assert policy['expected_tests'] == 12 and not policy['compiler_allowed'] and not policy['models_allowed']
        assert policy['limits'] == dict(memory_bytes=512*1024**2, maximum_processes=16, maximum_wall_seconds=600)
        before = source_closure(SDK)
        corpus = load('p7_common_corpus', OWN/'p7_common_corpus.py')
        tests = load('common409_new_tests', OWN/'test_p7_common_corpus.py')
        suite = unittest.defaultTestLoader.loadTestsFromModule(tests)
        with (OUT/'tests.stderr.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        counts = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        state['source_tests'] = counts
        assert counts == dict(tests_run=12, failures=0, errors=0, skipped=0)
        prior = Path(policy['accepted_compiler_helper']['path'])
        assert record(prior) == {key: policy['accepted_compiler_helper'][key] for key in ('bytes', 'sha256')}
        proof = corpus.compiler_core_unchanged((OWN/'native_test_extension.py').read_bytes(), prior.read_bytes())
        save(OUT/'compiler-core-identity.json', proof)
        common = corpus.specification(own['bin_commit'])
        location = corpus.plan(own, dict(common_corpus=common, corpus_scopes=corpus.SCOPES),
            dict(frozen_cpp_scope_reused=True, bin_commit=own['bin_commit']), OUT/'not-a-build')
        corpus.preflight(location)  # Read-only space/availability check. Never mkdir the common namespace.
        assert not location['directory'].exists()
        assert source_closure(SDK) == before
        state.update(complete=True, producer_root=own['root_commit'], compiled_sdk_unchanged=True,
            actual_read_only_common_namespace_preflight=True, common_namespace=str(location['directory']),
            real_accepted_compiler_functions_unchanged=proof['compiler_functions'],
            real_compile_link_execution_prefix_identical=True, accepted_compiler_helper=policy['accepted_compiler_helper'],
            no_old_compiler_or_source_suite_repeated=True, peer_deployment_or_numeric_admission=False)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'common-corpus409-job-01', memory_bytes=512*1024**2,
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
