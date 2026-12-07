"""Wait for the original build, admit retained results and project runtime bytes."""
import ast
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e')
BASE = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C/'startup-targeted307-artifacts-source-01'
OWNER = C/'startup-targeted307-artifacts-owner-01'
OUT = D/'Reviews/startup-targeted307-artifacts-01'
SOURCE = D/'Reviews/startup-targeted307-source-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent)+os.pathsep+os.environ.get('PATH', '')
os.environ['GIT_NO_LAZY_FETCH'] = '1'
sys.path.insert(0, str(BASE))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path = Path(path)
    for attempt in range(50):
        try:
            size = path.stat().st_size
            assert size <= 1024**2
            if size == 0:
                raise ValueError('incomplete_json_write')
            return json.loads(path.read_bytes())
        except (FileNotFoundError, PermissionError, json.JSONDecodeError, ValueError):
            if attempt == 49:
                raise
            time.sleep(.02)


def record(path):
    path = Path(path)
    with path.open('rb') as f:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(f, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+'\n').encode()
    assert len(raw) <= 1024**2
    Path(path).write_bytes(raw)


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                                   '-C', str(repo), *args], creationflags=0x08000000)


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_startup_targeted307_completed_artifact_admission', finished=False, complete=False,
                 phase='waiting_for_original_build_and_source_qualification', models_executed=False,
                 compiler_repeated=False, inventory_command_repeated=False, source_tests_repeated=False,
                 original_build_owner_promoted=False, native17_executed=False, full_P8_accepted=False)
    save(OUT/'verification.json', state)
    try:
        own = read(OWN/'source.json')
        assert record(__file__) == own['entry_record']
        item = own['pack']
        path = C/item['name']
        assert record(path) == {key: item[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as f:
            done = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'], stdin=f,
                                  capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
        assert git(CACHE, 'show', own['root_commit']+':'+own['workspace_path']) == Path(__file__).read_bytes()
        ast.parse(Path(__file__).read_bytes())
        deadline = time.monotonic()+21600
        while True:
            build_owner = read(C/'startup-sdk306-owner-01/result.json')
            source_owner_path = C/'startup-targeted307-source-owner-01/result.json'
            source_owner = read(source_owner_path) if source_owner_path.exists() else {}
            if build_owner.get('finished') and source_owner.get('finished'):
                break
            assert time.monotonic() < deadline, 'original_owner_observation_deadline'
            time.sleep(5)
        assert source_owner['complete'] and natural(source_owner['owned_job'])
        source_proof = read(SOURCE/'verification.json')
        assert source_proof['finished'] and source_proof['complete'] and source_owner['verification'] == dict(
            path=str(SOURCE/'verification.json'), **record(SOURCE/'verification.json'))
        assert source_proof['source_tests'] == dict(tests_run=12, failures=0, errors=0, skipped=0)
        before = source_closure(SDK)
        old_sources = {name: source_closure(BASE.parent/name) for name in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e','b80d969b')}
        assert before['root']['head'] == 'd23db61ea8a51d341b88c1be1fb756560437b141'
        assert git(CACHE, 'ls-tree', '-r', '-z', own['root_commit'], '--', 'Tests/Integration') == git(CACHE, 'ls-tree', '-r', '-z', before['root']['head'], '--', 'Tests/Integration')
        for name in ('Libraries/Nmsdk-PulseLib','Rdk'):
            assert git(CACHE, 'rev-parse', own['root_commit']+':'+name) == git(CACHE, 'rev-parse', before['root']['head']+':'+name)
        tools = SOURCE/'tools'
        for row in source_proof['source_records']:
            path = tools/row['staged_name']
            assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
            assert git(CACHE, 'show', source_proof['producer_root']+':'+row['workspace_path']) == path.read_bytes()
        sys.path.insert(0, str(tools))
        helper = importlib.import_module('startup_targeted_contract')
        assert Path(helper.__file__).resolve() == (tools/'startup_targeted_contract.py').resolve()
        metadata = dict(root_commit=source_proof['producer_root'], records=[
            helper.source_record(tools, Path(name).name)|{'workspace_path': name} for name in helper.TOOLS])
        recipe = read(SOURCE/'diagnostic-contract.json')
        assert recipe == helper.contract(SDK, metadata)
        cache = Path(r'C:\Projects\nmsdk-axone-builds')/helper.BUILD_NAME/'CMakeCache.txt'
        admitted = helper.completed_build(SDK, data=D, cache=cache)
        original = D/'Runtime'/helper.BUILD_NAME
        original_inventory = helper.inventory(original)
        projected = {name: row for name, row in original_inventory.items()
                     if not (name.startswith('Lib.CMake/') and name.lower().endswith('.lib'))}
        total = sum(row['bytes'] for row in projected.values())
        assert 0 < len(projected) <= 512 and total <= 2*1024**3
        assert 'Test_PulseLib_StorageComponents.exe' in projected and 'NeuroModelerConsole.exe' in projected
        assert shutil.disk_usage(D).free >= 64*1024**3+total
        projection = D/'Runtime'/helper.PROJECTION_NAME
        assert not projection.exists() and projection.resolve().is_relative_to((D/'Runtime').resolve(strict=True))
        projection.mkdir()
        for name, row in projected.items():
            path = projection/name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original/name, path)
            assert record(path) == row
        assert helper.inventory(projection) == projected and helper.inventory(original) == original_inventory
        assert helper.completed_build(SDK, data=D, cache=cache) == admitted
        assert source_closure(SDK) == before
        assert old_sources == {name: source_closure(BASE.parent/name) for name in old_sources}
        assert source_owner['verification'] == dict(path=str(SOURCE/'verification.json'), **record(SOURCE/'verification.json'))
        save(OUT/'diagnostic-contract.json', recipe)
        state.update(admitted, complete=True, producer_root=own['root_commit'],
            phase='artifacts_admitted_not_native_execution', runtime_projection=str(projection),
            runtime_files=projected, runtime_file_count=len(projected), runtime_total_bytes=total,
            source_qualification=dict(path=str(SOURCE/'verification.json'), **record(SOURCE/'verification.json')),
            all_six_previous_SDKs_unchanged=True, artifacts_only_not_native_execution=True)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_startup_targeted307_artifact_owner', finished=False, complete=False, models_executed=False)
    save(OWNER/'initial.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D/'Reviews/startup-targeted307-artifacts-job-01', memory_bytes=2*1024**3,
                         maximum_processes=16, maximum_wall_seconds=25200) as owned:
            job = owned.wait()
        state['owned_job'] = job
        state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
