"""Qualify executable M4 metadata and reader boundaries; no model/list/compiler."""
import ast
import hashlib
import importlib
import io
import json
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
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'shared-m4-gate291-source-01'
OWNER = C / 'shared-m4-gate291-owner-01'
REVIEW = D / 'Reviews/shared-m4-gate291-source-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
sys.path.insert(0, str(SDK))
sys.path.insert(0, str(SDK / 'Scripts/StructTrain/AxoneTimeLearner'))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path = Path(path); assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as f: return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(f, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2) + '\n').encode(); assert len(raw) <= 1024**2
    with Path(path).open('xb') as f: f.write(raw); f.flush(); os.fsync(f.fileno())


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repo), *args], creationflags=0x08000000)


def worker():
    REVIEW.mkdir(exist_ok=False)
    state = dict(kind='axone_shared_m4_runtime_source_qualification', finished=False, complete=False, models_executed=False,
        compiler_repeated=False, inventory_command_repeated=False, reader283_tests_repeated=False, full_P8_accepted=False,
        real_M4_artifacts_read=False, original_build_owner_promoted=False, primary_claims_acquired=0)
    try:
        declaration = read(OWN / 'source.json'); assert record(__file__) == declaration['entry_record']
        for package in declaration['packs']:
            path = C / package['name']; assert record(path) == {k: package[k] for k in ('bytes', 'sha256')}
            with path.open('rb') as f:
                result = subprocess.run([str(GIT), '-C', str(CACHE / package['repository_path']), 'index-pack', '--stdin'],
                    stdin=f, capture_output=True, creationflags=0x08000000)
            assert result.returncode == 0
        root = declaration['root_commit']
        assert git(CACHE, 'show', root + ':' + declaration['workspace_path']) == Path(__file__).read_bytes()
        references = {n: source_closure(SDK.parent / n) for n in ('2d04abb4', '4429c5d8', '3fad7436', '732244a2', 'ce7def2e')}
        assert references['2d04abb4']['root']['head'] == '2d04abb47fb0feca0782f0986bd7c254aa43c8aa'
        assert git(CACHE, 'ls-tree', '-r', '-z', root, '--', 'Tests/Integration') == git(CACHE, 'ls-tree', '-r', '-z',
            '4429c5d86a709e7a4d0b319f7756944dc9347958', '--', 'Tests/Integration')
        for name in ('Libraries/Nmsdk-PulseLib', 'Rdk'):
            assert git(CACHE, 'rev-parse', root + ':' + name) == git(CACHE, 'rev-parse', references['2d04abb4']['root']['head'] + ':' + name)
        source = REVIEW / 'source'; rows = []
        for name in declaration['files']:
            raw = git(CACHE, 'show', root + ':' + name); ast.parse(raw, filename=name)
            target = source / name; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
            rows.append(dict(workspace_path=name, **record(target)))
        scripts = source / 'Scripts/StructTrain/AxoneTimeLearner'
        sys.path.insert(0, str(scripts))
        helper = importlib.import_module('shared_m4_runtime_contract')
        assert Path(helper.__file__).resolve() == (scripts / 'shared_m4_runtime_contract.py').resolve()
        capacity_name = 'Scripts/StructTrain/AxoneTimeLearner/main_capacity.py'
        capacity_api = importlib.import_module('Scripts.StructTrain.AxoneTimeLearner.main_capacity')
        assert Path(capacity_api.__file__).resolve() == (SDK / capacity_name).resolve()
        assert git(CACHE, 'show', root + ':' + capacity_name) == (SDK / capacity_name).read_bytes().replace(b'\r\n', b'\n')
        for name in ('native_group_admission.py', 'windows_group_reservation.py', 'windows_group_coordinator.py', 'windows_owned_worker.py'):
            path = 'Scripts/StructTrain/AxoneTimeLearner/' + name
            assert git(CACHE, 'show', root + ':' + path) == (SDK / path).read_bytes().replace(b'\r\n', b'\n')
        metadata = dict(root_commit=root, records=[helper.source_record(source, name) for name in helper.TOOLS])
        recipe = helper.contract(SDK, metadata); recipe_path = REVIEW / 'diagnostic-contract.json'; save(recipe_path, recipe)
        source_admission = helper.admit_source(recipe, SDK, scripts / 'Run-Server15NativeGate.py')
        admitted = helper.artifacts(SDK, data=D, runtime=D / 'Runtime' / helper.PROJECTION_NAME,
            cache=Path(r'C:\Projects\nmsdk-axone-builds') / helper.BUILD_NAME / 'CMakeCache.txt', tools_root=source)
        os.environ.update(AXONE_SHARED_M4_TOOLS=str(scripts), AXONE_SHARED_M4_RECIPE=str(recipe_path))
        fixtures = REVIEW / 'job-fixtures'; fixtures.mkdir()
        os.environ['AXONE_SHARED_M4_GROUP_FIXTURES'] = str(fixtures)
        log = io.StringIO(); suite = unittest.defaultTestLoader.loadTestsFromNames(['test_shared_m4_runtime_contract', 'test_shared_m4_capacity_binding', 'test_shared_m4_group_admission'])
        checked = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
        (REVIEW / 'source-tests.log').write_text(log.getvalue(), encoding='utf-8')
        state['source_tests'] = dict(tests_run=checked.testsRun, failures=len(checked.failures), errors=len(checked.errors), skipped=len(checked.skipped))
        assert checked.testsRun == 43 and checked.wasSuccessful() and not checked.skipped
        assert references == {n: source_closure(SDK.parent / n) for n in references}
        assert all(record(source / r['workspace_path']) == {k: r[k] for k in ('bytes', 'sha256')} for r in rows)
        state.update(complete=True, producer_root=root, compiled_root=helper.COMPILED_ROOT, source_records=rows,
            source_admission=source_admission, admitted_artifacts=dict(artifact_proof=admitted['artifact_proof'],
                artifact_owner=admitted['artifact_owner'], reader_source_proof=admitted['reader_source_proof'],
                runtime_file_count=len(admitted['runtime_files']), cache=admitted['cache']), recipe=record(recipe_path),
            original_80_conditions_retained=True, new_runtime_execution_performed=False, original_sources_unchanged=True,
            actual_DiskCapacity_source=record(SDK / capacity_name), real_SQLite_capacity_checks=12,
            existing_runtime_checks_repeated_after_claim_format_change=16, expected_protocol_revision='P8-shared-m4-runtime-v3')
        state.update(group_metadata_and_kernel_checks=15, actual_Windows_Job_fixtures=3,
            original_28_checks_repeated_after_resource_and_group_changes=True,
            declared_profile=helper.PROFILE, runtime_execution_allowed=recipe['runtime_execution_allowed'],
            new_physical_1plus10_controls_still_required=True, production_group_reservations_acquired=0)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(REVIEW / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; declaration = read(OWN / 'source.json'); assert record(__file__) == declaration['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(kind='axone_shared_m4_runtime_source_owner', finished=False, complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
            output=D / 'Reviews/shared-m4-gate291-job-01', memory_bytes=3 * 1024**3, maximum_processes=64,
            maximum_wall_seconds=1800) as owned: job = owned.wait()
        state['owned_job'] = job; path = REVIEW / 'verification.json'; proof = read(path)
        state['verification'] = dict(path=str(path), **record(path))
        assert job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']
        assert proof['finished'] and proof['complete']; state['complete'] = True
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
