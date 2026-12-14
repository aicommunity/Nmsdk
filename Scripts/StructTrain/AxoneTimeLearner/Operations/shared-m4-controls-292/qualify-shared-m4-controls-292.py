"""Read frozen physical-control prerequisites and test only the new boundary."""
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
OWN = C / 'shared-m4-controls292-source-01'
OWNER = C / 'shared-m4-controls292-source-owner-01'
REVIEW = D / 'Reviews/shared-m4-controls292-source-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
sys.path[:0] = [str(SDK), str(SDK / 'Scripts/StructTrain/AxoneTimeLearner')]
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
    state = dict(kind='axone_shared_m4_control_pipeline_source_qualification', finished=False, complete=False, models_executed=False,
        compiler_repeated=False, inventory_command_repeated=False, source291_tests_repeated=False,
        physical_1plus10_executed=False, full_P8_accepted=False, native_processes_stopped=False)
    try:
        declaration = read(OWN / 'source.json'); assert record(__file__) == declaration['entry_record']
        for package in declaration['packs']:
            path = C / package['name']; assert record(path) == {k: package[k] for k in ('bytes', 'sha256')}
            with path.open('rb') as f:
                result = subprocess.run([str(GIT), '-C', str(CACHE / package['repository_path']), 'index-pack', '--stdin'],
                    stdin=f, capture_output=True, creationflags=0x08000000)
            assert result.returncode == 0
        root = declaration['root_commit']; assert git(CACHE, 'show', root + ':' + declaration['workspace_path']) == Path(__file__).read_bytes()
        references = {n: source_closure(SDK.parent / n) for n in ('2d04abb4', '4429c5d8', '3fad7436', '732244a2', 'ce7def2e')}
        assert git(CACHE, 'ls-tree', '-r', '-z', root, '--', 'Tests/Integration') == git(CACHE, 'ls-tree', '-r', '-z',
            '4429c5d86a709e7a4d0b319f7756944dc9347958', '--', 'Tests/Integration')
        for name in ('Libraries/Nmsdk-PulseLib', 'Rdk'):
            assert git(CACHE, 'rev-parse', root + ':' + name) == git(CACHE, 'rev-parse', references['2d04abb4']['root']['head'] + ':' + name)
        source = REVIEW / 'source'; rows = []
        for name in declaration['files']:
            raw = git(CACHE, 'show', root + ':' + name); ast.parse(raw, filename=name)
            target = source / name; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
            rows.append(dict(workspace_path=name, **record(target)))
        scripts = source / 'Scripts/StructTrain/AxoneTimeLearner'; sys.path.insert(0, str(scripts))
        helper = importlib.import_module('shared_m4_control_pipeline')
        assert Path(helper.__file__).resolve() == (scripts / 'shared_m4_control_pipeline.py').resolve()
        log = io.StringIO(); suite = unittest.defaultTestLoader.loadTestsFromName('test_shared_m4_control_pipeline')
        checked = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
        (REVIEW / 'source-tests.log').write_text(log.getvalue(), encoding='utf-8')
        state['source_tests'] = dict(tests_run=checked.testsRun, failures=len(checked.failures), errors=len(checked.errors), skipped=len(checked.skipped))
        assert checked.testsRun == 12 and checked.wasSuccessful() and not checked.skipped
        preflight, _, _, _ = helper.preflight(); state['preflight'] = preflight
        save(REVIEW / 'launch.json', helper.configuration(root))
        assert references == {n: source_closure(SDK.parent / n) for n in references}
        assert all(record(source / r['workspace_path']) == {k: r[k] for k in ('bytes', 'sha256')} for r in rows)
        state.update(complete=True, producer_root=root, source_records=rows, original_sources_unchanged=True,
            launch=record(REVIEW / 'launch.json'), old_195_216_13_or_science_changed=False,
            no_control_attempts_or_tickets_acquired=True)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(REVIEW / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; declaration = read(OWN / 'source.json'); assert record(__file__) == declaration['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(kind='axone_shared_m4_control_pipeline_source_owner', finished=False, complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
            output=D / 'Reviews/shared-m4-controls292-source-job-01', memory_bytes=3 * 1024**3, maximum_processes=64,
            maximum_wall_seconds=1800) as owned: job = owned.wait()
        state['owned_job'] = job; path = REVIEW / 'verification.json'; proof = read(path)
        state['verification'] = dict(path=str(path), **record(path))
        assert job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']
        assert proof['finished'] and proof['complete']; state['complete'] = True
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
