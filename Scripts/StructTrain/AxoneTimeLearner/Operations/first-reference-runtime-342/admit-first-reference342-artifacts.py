"""Admit the closed SDK333 gain build and copy a separate runtime projection; execute no models."""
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
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\ae208e34')
BASE = SDK.parent/'686dbaf1'
OWN = C/'first-reference342-artifacts-source-01'
OWNER = C/'first-reference342-artifacts-owner-01'
OUT = D/'Reviews/first-reference342-artifacts-01'
SOURCE = D/'Reviews/first-reference341-source-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path.insert(0, str(BASE))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path = Path(path)
    for attempt in range(50):
        try:
            assert 0 < path.stat().st_size <= 1024**2
            return json.loads(path.read_bytes())
        except (FileNotFoundError, PermissionError, json.JSONDecodeError, AssertionError):
            if attempt == 49:
                raise
            time.sleep(.02)


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+'\n').encode()
    assert len(raw) <= 1024**2
    temp = Path(path).with_suffix('.writing')
    temp.write_bytes(raw)
    os.replace(temp, path)


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                                   '-C', str(repo), *args], creationflags=0x08000000)


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_first_reference7_closed_artifact_admission', schema_version=2, finished=False, complete=False,
        phase='verifying_closed_build_and_audit340', models_executed=False, compiler_repeated=False,
        inventory_command_repeated=False, source_tests_repeated=False, native7_started=False, full_P8_accepted=False)
    save(OUT/'verification.json', state)
    try:
        own = read(OWN/'source.json')
        assert record(__file__) == own['entry_record']
        for item in own['packs']:
            pack = C/item['name']
            assert record(pack) == {key:item[key] for key in ('bytes', 'sha256')}
            with pack.open('rb') as stream:
                done = subprocess.run([str(GIT), '-C', str(CACHE/item['repository_path']), 'index-pack', '--stdin'], stdin=stream,
                                      capture_output=True, creationflags=0x08000000)
            assert done.returncode == 0
        assert git(CACHE, 'show', own['root_commit']+':'+own['workspace_path']) == Path(__file__).read_bytes()
        assert git(CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
        policy = json.loads(git(CACHE/'Bin','show',own['bin_commit']+
            ':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-feedback-first-reference-artifacts-source-v2.json'))
        assert policy['kind']=='axone_first_reference7_artifact_source_protocol' and not policy['runtime_execution_allowed']
        assert policy['schema_version']==2 and policy['qualification_source_root']=='a51ef16217d691d184b97678cf5a086f0853d9f0'
        assert policy['metadata_source_tests_expected']==31 and policy['original_build_owner_complete'] is False
        assert policy['individual_auxiliary_exit_times']=='unknown'
        assert policy['compiled_root']=='ae208e3474da72f928e032abf939c2508440160b'
        assert policy['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=3600)
        ast.parse(Path(__file__).read_bytes())
        build_owner_path = C/'feedback-sdk333-owner-01/result.json'
        build_owner = read(build_owner_path)
        assert build_owner['finished'] and build_owner['complete'] is False and natural(build_owner['build_owned_job'])
        source_owner_path = C/'first-reference341-source-owner-01/result.json'
        source_owner, source_proof = read(source_owner_path), read(SOURCE/'verification.json')
        assert record(source_owner_path)==own['qualification_owner_record']
        assert record(SOURCE/'verification.json')==own['qualification_proof_record']
        assert source_owner['finished'] and source_owner['complete'] and natural(source_owner['owned_job'])
        assert source_proof['finished'] and source_proof['complete'] and source_proof['producer_root'] == 'a51ef16217d691d184b97678cf5a086f0853d9f0'
        assert source_proof['source_tests'] == dict(tests_run=31, failures=0, errors=0, skipped=0)
        assert source_owner['verification'] == dict(path=str(SOURCE/'verification.json'), **record(SOURCE/'verification.json'))
        state['phase'] = 'verifying_original_closed_artifacts'
        save(OUT/'verification.json', state)
        before = {name:source_closure(SDK.parent/name) for name in
            ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e','b80d969b','d23db61e','686dbaf1','ae208e34')}
        assert before['ae208e34']['root']['head'] == 'ae208e3474da72f928e032abf939c2508440160b'
        assert git(CACHE, 'ls-tree', '-r', '-z', own['root_commit'], '--', 'Tests/Integration') == git(CACHE, 'ls-tree', '-r', '-z', before['ae208e34']['root']['head'], '--', 'Tests/Integration')
        for name in ('Libraries/Nmsdk-PulseLib','Rdk'):
            assert git(CACHE, 'rev-parse', own['root_commit']+':'+name) == git(CACHE, 'rev-parse', before['ae208e34']['root']['head']+':'+name)
        tools = SOURCE/'tools'
        for row in source_proof['source_records']:
            path = tools/row['staged_name']
            assert record(path) == {key:row[key] for key in ('bytes','sha256')}
            assert git(CACHE, 'show', source_proof['producer_root']+':'+row['workspace_path']) == path.read_bytes()
        sys.path.insert(0, str(tools))
        helper = importlib.import_module('feedback_first_reference_runtime_contract')
        assert Path(helper.__file__).resolve() == (tools/'feedback_first_reference_runtime_contract.py').resolve()
        metadata = dict(root_commit=source_proof['producer_root'], records=[helper.source_record(tools, Path(name).name) |
            {'workspace_path':name} for name in helper.TOOLS])
        recipe = read(SOURCE/'candidate-recipe.json')
        assert recipe == helper.contract(SDK, metadata)
        cache = Path(r'C:\Projects\nmsdk-axone-builds')/helper.BUILD_NAME/'CMakeCache.txt'
        admitted = helper.completed_build(SDK, data=D, cache=cache)
        assert len(admitted['build_closure_recovery'])==2
        assert admitted['original_build_owner_complete'] is False
        assert admitted['individual_auxiliary_same_handle_exit_attested'] is False
        assert admitted['auxiliary_exit_times_status']=='unknown'
        original = D/'Runtime'/helper.BUILD_NAME
        original_inventory = helper.inventory(original)
        projected = {name:row for name,row in original_inventory.items()
                     if not (name.startswith('Lib.CMake/') and name.lower().endswith('.lib'))}
        total = sum(row['bytes'] for row in projected.values())
        assert 0 < len(projected) <= 512 and total <= 2*1024**3
        assert 'Test_PulseLib_StorageComponents.exe' in projected and 'NeuroModelerConsole.exe' in projected
        assert shutil.disk_usage(D).free >= 64*1024**3+total
        projection = D/'Runtime'/helper.PROJECTION_NAME
        assert not projection.exists() and projection.resolve().is_relative_to((D/'Runtime').resolve(strict=True))
        projection.mkdir()
        for name,row in projected.items():
            path = projection/name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original/name, path)
            assert record(path) == row
        assert helper.inventory(projection) == projected and helper.inventory(original) == original_inventory
        assert helper.completed_build(SDK, data=D, cache=cache) == admitted
        assert before == {name:source_closure(SDK.parent/name) for name in before}
        assert source_owner['verification'] == dict(path=str(SOURCE/'verification.json'), **record(SOURCE/'verification.json'))
        save(OUT/'diagnostic-contract.json', recipe)
        state.update(admitted, complete=True, producer_root=own['root_commit'],
            phase='artifacts_admitted_not_native_execution', runtime_projection=str(projection),
            runtime_files=projected, runtime_file_count=len(projected), runtime_total_bytes=total,
            source_qualification=dict(path=str(SOURCE/'verification.json'), **record(SOURCE/'verification.json')),
            source_qualification_owner=dict(path=str(source_owner_path), **record(source_owner_path)),
            artifact_source_policy=policy,
            all_nine_source_closures_unchanged=True, artifacts_only_not_native_execution=True)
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
    state = dict(kind='axone_first_reference7_artifact_owner', finished=False, complete=False, models_executed=False)
    save(OWNER/'initial.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
            output=D/'Reviews/first-reference342-artifacts-job-01', memory_bytes=2*1024**3,
            maximum_processes=16, maximum_wall_seconds=3600) as owned:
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
