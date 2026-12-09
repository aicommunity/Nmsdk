"""Bounded qualification of the new P7 host profile; no compiler or model."""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback
import unittest

sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
OWN = C/'p7-host-control455-source-01'
BASE = Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
OUT = Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p7-host-profile455-01')
OWNER = C/'p7-host-profile455-owner-01'
JOB = C/'p7-host-profile455-job-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
CACHE = C.parent/'nmsdk-axone-timelearner'


def read(path):
    assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    assert path.stat().st_size <= 1024**2
    raw = path.read_bytes()
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def save(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()
    assert len(raw) <= 1024**2
    with path.open('xb') as stream:
        stream.write(raw)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, finished=False, models_executed=False, compiler_executed=False,
                 scientific_P7_admitted=False, old_source_suites_repeated=False)
    try:
        own = read(OWN/'source.json')
        for row in own['packs']:
            assert row['repository_path'] in ('', 'Bin') and Path(row['name']).name == row['name']
            path = OWN/row['name'];actual = record(path)
            assert all(actual[k] == row[k] for k in ('bytes', 'sha256'))
            with path.open('rb') as stream:
                result = subprocess.run([str(GIT), '-C', str(CACHE/row['repository_path']), 'index-pack', '--stdin'],
                                        stdin=stream, capture_output=True, timeout=120, creationflags=0x08000000)
            assert result.returncode == 0, result.stderr.decode(errors='replace')
        sys.path.insert(0, str(OWN))
        import p7_control_host_profile as p
        q = own['qualification_entry'];actual = record(Path(__file__))
        assert all(actual[k] == q[k] for k in ('bytes', 'sha256'))
        assert Path(__file__).read_bytes() == p.git_blob(CACHE, own['root_commit'], q['workspace_path'])
        binding = p.packet_binding();state['source_binding'] = binding
        parsed = []
        for row in own['files']:
            path = OWN/row['name'];ast.parse(path.read_bytes());parsed.append(row['name'])
        ast.parse(Path(__file__).read_bytes());state['own_sources_parsed'] = len(parsed)+1
        transformed = {}
        for role, (name, oid) in p.BASE.items():
            tree, changes = p.transformed(role, (p.SCRIPTS/name).read_bytes())
            # Compile the exact AST without importing or calling its algorithm.
            compile(tree, str(p.SCRIPTS/name), 'exec')
            transformed[role] = dict(base_blob=oid, declared_ast_changes=changes)
        state['base_algorithm_adaptations'] = transformed
        import test_p7_control_host_profile as tests
        suite = unittest.defaultTestLoader.loadTestsFromModule(tests)
        with (OUT/'new-source-tests.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        counts = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        state['source_tests'] = counts
        assert counts == dict(tests_run=7, failures=0, errors=0, skipped=0), counts
        assert p.packet_binding() == binding
        state.update(complete=True, runtime_execution_allowed=False,
                     actual_serial_plus_ten_not_yet_executed=True, frozen_sdk_unchanged=True)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True;save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    sys.path.insert(0, str(BASE))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    OWNER.mkdir(exist_ok=False)
    state = dict(complete=False, finished=False, models_executed=False, compiler_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'], output=JOB,
                         memory_bytes=1024**3, maximum_processes=16, maximum_wall_seconds=1800) as job:
            closed = job.wait()
        state['owned_job'] = closed
        if (OUT/'verification.json').is_file():
            proof = read(OUT/'verification.json');state['verification'] = record(OUT/'verification.json')
            state['complete'] = proof['complete'] and closed['execution'] == 'completed' and closed['validity'] == 'valid' and \
                closed['returncode'] == 0 and closed['all_processes_closed'] and not closed['descendants_terminated']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True;save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
