"""Qualify the new gate and admit completed SDK artifacts without models/rebuilds."""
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
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\4429c5d8')
BASE = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'bank-sdk287-artifacts-source-01'
OWNER = C / 'bank-sdk287-artifacts-owner-01'
REVIEW = D / 'Reviews/bank-sdk287-artifacts-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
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
    state = dict(kind='axone_bank_targeted_source_and_artifact_admission', finished=False, complete=False,
                 models_executed=False, compiler_repeated=False, inventory_command_repeated=False,
                 original_build_owner_promoted=False, native13_executed=False, full_P8_accepted=False)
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
        assert before['root']['head'] == '4429c5d86a709e7a4d0b319f7756944dc9347958'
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
        helper = importlib.import_module('bank_feedback_targeted_contract')
        assert Path(helper.__file__).resolve() == (tools / 'bank_feedback_targeted_contract.py').resolve()
        metadata = dict(root_commit=manifest['root_commit'], records=[helper.source_record(tools, Path(name).name) |
                          {'workspace_path': name} for name in helper.TOOLS])
        recipe = helper.contract(SDK, metadata)
        assert helper.admit_source(recipe, SDK, tools / 'Run-Server15NativeGate.py')['compiled_root_commit'] == helper.COMPILED_ROOT
        work = REVIEW / 'fault-fixtures'
        work.mkdir()
        os.environ.update(AXONE_BANK_SOURCE=str(SDK), AXONE_BANK_TOOLS=str(tools), AXONE_BANK_WORK=str(work),
                          AXONE_BANK_TOOLS_COMMIT=manifest['root_commit'])
        suite = unittest.defaultTestLoader.loadTestsFromName('test_bank_feedback_targeted_contract')
        log = io.StringIO()
        checked = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
        (REVIEW / 'source-tests.log').write_text(log.getvalue())
        state['source_tests'] = dict(tests_run=checked.testsRun, failures=len(checked.failures), errors=len(checked.errors), skipped=len(checked.skipped))
        save(REVIEW / 'verification.json', state)
        assert checked.testsRun == 12 and checked.wasSuccessful() and not checked.skipped
        cache = Path(r'C:\Projects\nmsdk-axone-builds') / helper.BUILD_NAME / 'CMakeCache.txt'
        admitted = helper.completed_build(SDK, data=D, cache=cache)
        assert admitted['original_build_owner_promoted'] is False
        original = D / 'Runtime' / helper.BUILD_NAME
        projected = {name: ref for name, ref in helper.inventory(original).items()
                     if not (name.startswith('Lib.CMake/') and name.lower().endswith('.lib'))}
        assert projected and shutil.disk_usage(D).free >= 64 * 1024**3 + sum(r['bytes'] for r in projected.values())
        projection = D / 'Runtime' / helper.PROJECTION_NAME
        assert not projection.exists() and projection.resolve().is_relative_to((D / 'Runtime').resolve(strict=True))
        projection.mkdir()
        for name, ref in projected.items():
            path = projection / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original / name, path)
            assert record(path) == ref
        assert helper.inventory(projection) == projected
        assert helper.completed_build(SDK, data=D, cache=cache) == admitted
        assert source_closure(SDK) == before
        assert all(record(tools / r['staged_name']) == {k: r[k] for k in ('bytes', 'sha256')} for r in records)
        save(REVIEW / 'diagnostic-contract.json', recipe)
        state.update(admitted, complete=True, producer_root=manifest['root_commit'], source_records=records,
                     runtime_projection=str(projection), runtime_files=projected, runtime_file_count=len(projected),
                     parsed_python_sources=len(records), CPP_namespace_unchanged=True, artifacts_only_not_native_execution=True)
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
    state = dict(kind='axone_bank_targeted_artifact_owner', finished=False, complete=False, models_executed=False)
    save(OWNER / 'initial.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D / 'Reviews/bank-sdk287-artifacts-job-01', memory_bytes=2 * 1024**3,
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
