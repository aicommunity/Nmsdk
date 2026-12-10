"""Server15 source qualification of actual scientific entry projections."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
VIEW = C.parent/'nmsdk-axone-sdks/4683d09e-p7read-01'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p7-scientific-entries469-source-01'
OUT = D/'Reviews/p7-scientific-entries469-01'
JOB = C/'p7-scientific-entries469-job-01'
CONTROL = C/'p7-complete-control466-source-01'
ROOT = '4683d09e347a2fcbfe3e8cdf60458204e24365ba'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')


def need(condition, reason):
    if not condition:raise ValueError('P7_scientific469_'+reason)


def record(path):
    path = Path(path);before = path.stat()
    need(path.is_file() and not path.is_symlink() and not path.is_junction() and 0 <= before.st_size <= 1024**2,
         'bounded_regular_source')
    raw = path.read_bytes();after = path.stat()
    need((before.st_ino, before.st_size, before.st_mtime_ns) == (after.st_ino, after.st_size, after.st_mtime_ns),
         'unchanged_source_read')
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):record(path);return json.loads(Path(path).read_bytes())


def save(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()
    need(len(raw) <= 1024**2, 'output_budget')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(repo, commit, name):
    result = subprocess.run([str(GIT), '-C', str(repo), 'show', commit+':'+name],
                            capture_output=True, timeout=60, creationflags=0x08000000)
    need(result.returncode == 0 and 0 < len(result.stdout) <= 1024**2, 'git_source')
    return result.stdout


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path);module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module;spec.loader.exec_module(module);return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and type(job['returncode']) is int and
            job['returncode'] == 0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def declaration():
    own = read(OWN/'source.json');policy = read(OWN/'protocol.json')
    need(own['kind'] == 'axone_P7_scientific_actor_entries_source' and len(own['files']) == 3 and
         {row['name'] for row in own['files']} == {'p7_scientific_actor_entries.py',
          'test_p7_scientific_actor_entries.py', 'qualify-scientific-entries469.py'}, 'source_schema')
    for row in own['files']:
        path = OWN/row['name'];ref = record(path)
        need(all(ref[k] == row[k] for k in ('bytes', 'sha256')) and
             path.read_bytes() == blob(CACHE, own['root_commit'], row['workspace_path']), 'actual_source_git_bytes')
        ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes() == (OWN/Path(__file__).name).read_bytes() and
         (OWN/'protocol.json').read_bytes() == blob(CACHE/'Bin', own['bin_commit'], own['policy_workspace_path']) and
         policy['kind'] == 'axone_P7_scientific_actor_entries_protocol' and policy['schema_version'] == 1 and
         policy['execution_root'] == ROOT and policy['new_source_tests'] == 10 and
         policy['frozen_roles'] == ['group', 'matrix', 'resume', 'archived', 'case_reader', 'gate'] and
         policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=4, maximum_wall_seconds=1800) and
         all(policy[k] is True for k in ('original_numerical_arguments_preserved', 'actual_and_base_producers_distinct',
             'all16740_and_no_replay_logic_preserved')) and
         all(policy[k] is False for k in ('models_allowed', 'compiler_allowed', 'runtime_execution_allowed', 'scientific_P7_admitted')),
         'published_source_policy')
    pair = subprocess.run([str(GIT), '-C', str(CACHE), 'rev-parse', own['root_commit']+':Bin'],
                          capture_output=True, timeout=60, creationflags=0x08000000)
    need(pair.returncode == 0 and pair.stdout.decode().strip() == own['bin_commit'], 'source_gitlink')
    return own


def worker():
    state = dict(complete=False, finished=False, models_executed=False, compiler_executed=False,
                 scientific_P7_admitted=False, runtime_execution_authorized=False)
    try:
        need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
        os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
        own = declaration()
        operations_path = CONTROL/'p7_complete_control_operations.py'
        need(operations_path.read_bytes() == blob(CACHE, 'fdb47a02526909f762c4a86fcbc6b5cda14856cb',
             'Scripts/StructTrain/AxoneTimeLearner/'+operations_path.name), 'qualified_control_operations')
        sys.path[:0] = [str(OWN), str(CONTROL), str(VIEW), str(VIEW/'Scripts/StructTrain/AxoneTimeLearner')]
        operations = load('P7_scientific469_retained_operations', operations_path)
        operations.legacy().operations().configure_environment();p, binding = operations.source_binding()
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before = source_closure(VIEW)
        adapter = load('p7_scientific_actor_entries', OWN/'p7_scientific_actor_entries.py')
        originals, refs = {}, {}
        for role, (name, oid) in adapter.BASE.items():
            path = VIEW/'Scripts/StructTrain/AxoneTimeLearner'/name
            raw = path.read_bytes();published = blob(CACHE, ROOT, 'Scripts/StructTrain/AxoneTimeLearner/'+name)
            need(adapter.checked(role, raw) == published.replace(b'\r\n', b'\n'), 'real_frozen_source_'+role)
            originals[role] = raw;refs[role] = record(path)
        tests = load('P7_scientific469_actual_tests', OWN/'test_p7_scientific_actor_entries.py')
        tests.ACTUAL = dict(sources=originals, source=VIEW/'Scripts/StructTrain/AxoneTimeLearner')
        with (OUT/'source-tests.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        state['source_tests'] = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        need(state['source_tests'] == dict(tests_run=10, failures=0, errors=0, skipped=0), 'ten_new_entry_checks')
        for ref in refs.values():need(record(ref['path']) == ref, 'frozen_algorithm_changed')
        need(source_closure(VIEW) == before and operations.source_binding()[1] == binding and declaration() == own,
             'source_or_retained_binding_changed')
        state.update(complete=True, producer_root=own['root_commit'], producer_bin=own['bin_commit'],
                     actual_frozen_algorithms=refs, python_AST_compiled_not_executed=True,
                     old_suites_repeated=False, actual_scientific_actor_integration_complete=False,
                     actor_probes_performed=False, input468_qualification_not_replaced=True)
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    need(not sys.argv[1:], 'arguments');OUT.mkdir(exist_ok=False)
    sys.path.insert(0, str(VIEW))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'], output=JOB,
                     memory_bytes=2*1024**3, maximum_processes=4, maximum_wall_seconds=1800) as owned:
        closed = owned.wait()
    save(OUT/'owner.json', closed)
    return 0 if natural(closed) else 1


if __name__ == '__main__':raise SystemExit(main())
