"""Qualify only corrected response handling; retain16 unchanged artifact tests."""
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
OWN = C/'full-p7-artifacts412-qualification-source-02'
OWNER = C/'full-p7-artifacts412-qualification-owner-02'
OUT = D/'Reviews/full-p7-artifacts412-qualification-02'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import argv, git, read, record, save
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
    assert record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}
    return read(ref['path'])


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, executable_invoked=False, models_executed=False,
                 scientific_P7_admitted=False, actual_artifact_controller_registered=False)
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
        assert policy['kind'] == 'axone_full_bound_P7_artifact_qualification' and policy['schema_version'] == 2
        assert policy['expected_tests'] == 4 and not policy['compiler_allowed'] and not policy['models_allowed']
        assert policy['limits'] == dict(memory_bytes=512*1024**2, maximum_processes=16, maximum_wall_seconds=600)
        previous = policy['prior_failure']
        failed_owner, failed_proof = bound(previous['owner']), bound(previous['proof'])
        assert failed_owner['finished'] and not failed_owner['complete'] and failed_proof['finished'] and not failed_proof['complete']
        assert failed_owner['verification'] == previous['proof']
        failed_job = failed_owner['owned_job']
        assert failed_job['execution'] == 'process_error' and failed_job['validity'] == 'valid' and failed_job['returncode'] == 1
        assert failed_job['all_processes_closed'] and not failed_job['descendants_terminated']
        assert failed_proof['source_tests'] == dict(tests_run=16, failures=0, errors=0, skipped=0)
        assert 'compile.rsp' in failed_proof['error'] and failed_proof['error'].rstrip().endswith('AssertionError')
        assert failed_owner['models_executed'] is False
        assert all(failed_proof[key] is False for key in ('compiler_executed', 'executable_invoked', 'models_executed'))
        old_tests = C/'full-p7-artifacts412-qualification-source-01/test_full_bound_p7_artifacts.py'
        assert old_tests.read_bytes() == (OWN/'test_full_bound_p7_artifacts.py').read_bytes() == git(
            GIT, CACHE, 'show', 'd6379fdf74227028a9fd3684f989c65d30bb0fca:Scripts/StructTrain/AxoneTimeLearner/test_full_bound_p7_artifacts.py')
        old_module = C/'full-p7-artifacts412-qualification-source-01/full_bound_p7_artifacts.py'
        assert old_module.read_bytes() == git(GIT, CACHE, 'show', 'd6379fdf74227028a9fd3684f989c65d30bb0fca:Scripts/StructTrain/AxoneTimeLearner/full_bound_p7_artifacts.py')
        old_tree, new_tree = ast.parse(old_module.read_bytes()), ast.parse((OWN/'full_bound_p7_artifacts.py').read_bytes())
        old_functions = {n.name: n for n in old_tree.body if isinstance(n, ast.FunctionDef)}
        new_functions = {n.name: n for n in new_tree.body if isinstance(n, ast.FunctionDef)}
        assert set(new_functions) == set(old_functions)|{'check_compiler_response'}
        assert all(ast.dump(node) == ast.dump(new_functions[name]) for name, node in old_functions.items())
        added_import = ast.dump(ast.parse('import subprocess').body[0])
        old_other = [ast.dump(n) for n in old_tree.body if not isinstance(n, ast.FunctionDef)]
        new_other = [ast.dump(n) for n in new_tree.body if not isinstance(n, ast.FunctionDef) and ast.dump(n) != added_import]
        assert old_other == new_other
        state.update(retained_source_tests=16, retained_artifact_functions_ast_identical=True,
                     prior_failure_owner=previous['owner'], prior_failure_proof=previous['proof'])
        before = source_closure(SDK)
        load('full_bound_p7_artifacts', OWN/'full_bound_p7_artifacts.py')
        tests = load('artifacts412_response_tests', OWN/'test_full_p7_response412.py')
        suite = unittest.defaultTestLoader.loadTestsFromModule(tests)
        with (OUT/'tests.stderr.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        counts = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        state['source_tests'] = counts
        assert counts == dict(tests_run=4, failures=0, errors=0, skipped=0)
        accepted = policy['accepted373']; old_owner, old_proof = bound(accepted['owner']), bound(accepted['proof'])
        assert old_owner['complete'] and old_owner['finished'] and natural(old_owner['owned_job']) and old_proof['complete']
        assert old_owner['verification'] == accepted['proof']
        prior = D/'Reviews/native-extension373-build-01'
        plan = read(prior/'build-plan.json'); compiled = read(prior/'compile-result.json')
        assert compiled == old_proof['compile_result'] and record(prior/'compile.rsp') == compiled['response']
        import full_bound_p7_artifacts as artifacts
        response = (prior/'compile.rsp').read_text(encoding='utf-8')
        parsed = argv('cl.exe '+response)[1:]; expected = plan['compile_arguments'][1:]
        assert len(parsed) == len(expected) and parsed[:-1] == expected[:-1] and parsed[-1] == expected[-1]+'\n'
        artifacts.check_compiler_response(plan['compile_arguments'], response)
        state['original_terminal_newline_counterexample_confirmed'] = True
        state['response_parser_source'] = dict(path=str(prior/'compile.rsp'), **record(prior/'compile.rsp'))
        driver = load('artifacts412_actual_entry_import_only', OWN/'admit-full-p7-runtime412.py')
        assert not any(path.exists() for path in (driver.OWNER, driver.OUT, C/'full-p7-artifacts412-job-01'))
        assert source_closure(SDK) == before
        state.update(complete=True, producer_root=own['root_commit'], compiled_sdk_unchanged=True,
            real373_response_parser_probe=True, actual_entry_imported_without_execution=True,
            actual_artifact_namespaces_untouched=True, fixture_manifest_is_not_actual_runtime=True,
            no_old_source_suites_repeated=True, actual_full_bound_build_executed=False,
            actual_runtime_manifest_created=False)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'full-p7-artifacts412-qualification-job-02', memory_bytes=512*1024**2,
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
