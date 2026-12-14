"""Qualify the new seventeen-test gate; never access unfinished build artifacts."""
import ast
import hashlib
import importlib
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import traceback
import unittest
from pathlib import Path

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e')
BASE = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'startup-targeted307-source-01'
OWNER = C / 'startup-targeted307-source-owner-01'
REVIEW = D / 'Reviews/startup-targeted307-source-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
os.environ['GIT_NO_LAZY_FETCH'] = '1'
sys.path.insert(0, str(BASE))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def small(path):
    assert 0 < Path(path).stat().st_size <= 1024**2
    return json.loads(Path(path).read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2) + '\n').encode()
    assert len(raw) <= 1024**2
    path.write_bytes(raw)


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                                    '-C', str(repo), *args], creationflags=0x08000000)


def worker():
    REVIEW.mkdir(exist_ok=False)
    state = dict(kind='axone_startup_targeted307_source_qualification', finished=False, complete=False,
                 models_executed=False, compiler_repeated=False, inventory_command_repeated=False,
                 original_build_owner_promoted=False, runtime_artifacts_accessed=False, native17_executed=False, full_P8_accepted=False)
    try:
        manifest = small(OWN / 'source.json')
        assert record(__file__) == manifest['entry_record']
        for package in manifest['packs']:
            path = C / package['name']
            assert record(path) == {k: package[k] for k in ('bytes', 'sha256')}
            with path.open('rb') as stream:
                result = subprocess.run([str(GIT), '-C', str(CACHE / package['repository_path']), 'index-pack', '--stdin'],
                                        stdin=stream, capture_output=True, creationflags=0x08000000)
            assert result.returncode == 0
        assert git(CACHE, 'show', manifest['root_commit'] + ':' + manifest['workspace_path']) == Path(__file__).read_bytes()
        before = source_closure(SDK)
        assert before['root']['head'] == 'd23db61ea8a51d341b88c1be1fb756560437b141'
        old_sources = {name: source_closure(BASE.parent/name) for name in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e','b80d969b')}
        assert git(CACHE, 'ls-tree', '-r', '-z', manifest['root_commit'], '--', 'Tests/Integration') == git(CACHE, 'ls-tree', '-r', '-z', before['root']['head'], '--', 'Tests/Integration')
        assert git(CACHE, 'rev-parse', manifest['root_commit'] + ':Libraries/Nmsdk-PulseLib') == git(CACHE, 'rev-parse', before['root']['head'] + ':Libraries/Nmsdk-PulseLib')
        assert git(CACHE, 'rev-parse', manifest['root_commit'] + ':Rdk') == git(CACHE, 'rev-parse', before['root']['head'] + ':Rdk')
        tools = REVIEW / 'tools'
        tools.mkdir()
        records = []
        for name in manifest['files']:
            raw = git(CACHE, 'show', manifest['root_commit'] + ':' + name)
            ast.parse(raw, filename=name)
            path = tools / Path(name).name
            path.write_bytes(raw)
            records.append(dict(workspace_path=name, staged_name=path.name, **record(path)))
        sys.path.insert(0, str(tools))
        helper = importlib.import_module('startup_targeted_contract')
        assert Path(helper.__file__).resolve() == (tools / 'startup_targeted_contract.py').resolve()
        metadata = dict(root_commit=manifest['root_commit'], records=[helper.source_record(tools, Path(name).name) |
                          {'workspace_path': name} for name in helper.TOOLS])
        recipe = helper.contract(SDK, metadata)
        assert helper.admit_source(recipe, SDK, tools / 'Run-Server15NativeGate.py')['compiled_root_commit'] == helper.COMPILED_ROOT
        work = REVIEW / 'fault-fixtures'
        work.mkdir()
        os.environ.update(AXONE_STARTUP_SOURCE=str(SDK), AXONE_STARTUP_TOOLS=str(tools), AXONE_STARTUP_WORK=str(work),
                          AXONE_STARTUP_TOOLS_COMMIT=manifest['root_commit'])
        suite = unittest.defaultTestLoader.loadTestsFromName('test_startup_targeted_contract')
        log = io.StringIO()
        checked = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
        (REVIEW / 'source-tests.log').write_text(log.getvalue())
        state['source_tests'] = dict(tests_run=checked.testsRun, failures=len(checked.failures), errors=len(checked.errors), skipped=len(checked.skipped))
        save(REVIEW / 'verification.json', state)
        assert checked.testsRun == 12 and checked.wasSuccessful() and not checked.skipped
        assert source_closure(SDK) == before
        assert old_sources == {name: source_closure(BASE.parent/name) for name in old_sources}
        assert all(record(tools / r['staged_name']) == {k: r[k] for k in ('bytes', 'sha256')} for r in records)
        save(REVIEW / 'diagnostic-contract.json', recipe)
        state.update(complete=True, producer_root=manifest['root_commit'], source_records=records,
                     compiled_root=helper.COMPILED_ROOT, targeted_ids=recipe['expected_test_ids'],
                     parsed_python_sources=len(records), CPP_namespace_unchanged=True, all_six_previous_SDKs_unchanged=True,
                     completed_build_and_artifact_admission_still_required=True, source_only_not_native_execution=True)
        # All short Git helpers have returned; let their console auxiliaries leave.
        time.sleep(.25)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(REVIEW / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    manifest = small(OWN / 'source.json')
    assert record(__file__) == manifest['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_startup_targeted307_source_owner', finished=False, complete=False, models_executed=False)
    save(OWNER / 'initial.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D / 'Reviews/startup-targeted307-source-job-01', memory_bytes=2 * 1024**3,
                         maximum_processes=16, maximum_wall_seconds=3600) as owned:
            result = owned.wait()
        state['owned_job'] = result
        proof = small(REVIEW / 'verification.json')
        state['verification'] = dict(path=str(REVIEW / 'verification.json'), **record(REVIEW / 'verification.json'))
        assert result['execution'] == 'completed' and result['validity'] == 'valid' and result['returncode'] == 0
        assert result['all_processes_closed'] and not result['descendants_terminated'] and proof['finished'] and proof['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
