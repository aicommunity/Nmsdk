"""Finite readback and runtime copy of the closed build, never compile/replay."""
import ast, hashlib, importlib, json, os, shutil, socket, subprocess, sys, traceback
from pathlib import Path

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
COMPILED = '2d04abb47fb0feca0782f0986bd7c254aa43c8aa'
NAME = '2d04abb4-axone-shared-release-01'
OWN = C/'shared-m4-artifacts283-source-01'
OWNER = C/'shared-m4-artifacts283-owner-01'
REVIEW = D/'Reviews/shared-m4-artifacts283-01'
PROJECTION = D/'Runtime/2d04abb4-shared-m4-projection-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent)+os.pathsep+os.environ.get('PATH', '')
sys.path[:0] = [str(SDK/'Scripts/StructTrain/AxoneTimeLearner'), str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import shared_training_foundations_contract as utilities


def small(path):
    assert Path(path).stat().st_size <= 1024**2
    return json.loads(Path(path).read_bytes())


def record(path):
    with Path(path).open('rb') as stream:
        return dict(bytes=Path(path).stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    text = json.dumps(value, indent=2)+'\n'
    assert len(text.encode()) <= 1024**2
    path.write_text(text)


def git(repository, *arguments):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repository), *arguments], creationflags=0x08000000)


def worker():
    REVIEW.mkdir(exist_ok=False)
    state = dict(kind='axone_shared_m4_completed_artifacts_admission', finished=False, complete=False, models_executed=False,
                 compiler_repeated=False, inventory_command_repeated=False, original_build_owner_promoted=False,
                 original_job_natural=False, physical_tests_executed=0, full_P8_accepted=False)
    try:
        manifest = small(OWN/'source.json')
        assert record(__file__) == manifest['entry_record']
        pack = C/manifest['pack']['name']
        assert record(pack) == {k: manifest['pack'][k] for k in ('bytes', 'sha256')}
        with pack.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'], stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
        raw = git(CACHE, 'show', manifest['root_commit']+':'+manifest['workspace_path'])
        assert raw == Path(__file__).read_bytes()
        ast.parse(raw)
        before = source_closure(SDK)
        assert before['root']['head'] == COMPILED and all(r['status'] == '' and ('recorded_gitlink' not in r or r['head'] == r['recorded_gitlink']) for r in before.values())
        for prefix, repository in (('Tests/Integration', CACHE), ('Core', CACHE/'Libraries/Nmsdk-PulseLib')):
            compiled = COMPILED if repository == CACHE else '67de11685dbbdbf6da35a5507b976c165af7474a'
            current = manifest['root_commit'] if repository == CACHE else git(CACHE, 'rev-parse', manifest['root_commit']+':Libraries/Nmsdk-PulseLib').decode().strip()
            assert git(repository, 'ls-tree', '-r', '-z', current, '--', prefix) == git(repository, 'ls-tree', '-r', '-z', compiled, '--', prefix)
        base = C/'shared-m4-sdk282-build-owner-01'
        owner_path, controller_path = base/'result.json', base/'build-controller/result.json'
        owner, controller = small(owner_path), small(controller_path)
        review = D/('Reviews/build-axone-shared-'+COMPILED[:8]+'-01')
        job, owned, request = (small(review/name) for name in ('result.json', 'owned-process.json', 'request.json'))
        built_path = D/'Builds'/('build-axone-shared-'+COMPILED[:8]+'-01/build-result.json')
        built = small(built_path)
        assert owner['finished'] is True and owner['complete'] is False and owner['root_commit'] == COMPILED
        assert controller == owner['build_result'] and controller['finished'] and controller['complete'] and controller['full_sdk_compiled']
        assert controller['root_commit'] == COMPILED and controller['models_executed'] is False and controller['physical_tests_executed'] == 0
        assert controller['linked_required_native_test_inventory'] == 296 and controller['source_before'] == controller['source_after'] == before
        assert owner['reference_sources_after'] == owner['preparation']['reference_sources'] and owner['preparation']['prepared_source_closure'] == before
        assert all(owner[k]['finished'] and owner[k]['complete'] for k in ('preflight', 'preparation'))
        assert all(utilities.natural(owner[k]) for k in ('preflight_owned_job', 'preparation_owned_job'))
        assert owner['preflight']['physical_tests_declared'] == 296 and owner['preparation']['accepted_source_files'] == 614
        assert built['completed'] and built['error'] is None and all(built[k] == 0 for k in ('configure_exit', 'build_exit', 'deployment_exit'))
        recipe = small(SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-shared-m4-full-sdk-v1.json')
        assert [r['target'] for r in built['preflight_exits']] == recipe['preflight_targets'] and len(built['preflight_exits']) == 4
        assert all(r['exit_code'] == 0 for r in built['preflight_exits'])
        assert owner['build_owned_job'] == job and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] is True
        assert job['execution'] == 'descendants_remaining' and job['descendants_terminated'] is True
        assert job['job_name'] == owned['job_name'] == request['job_name'] == r'Local\AxoneWorker-4db40563-eeff-4f3b-a49c-8c6acb6a5624'
        assert job['process_times']['creation_filetime'] == owned['creation_filetime'] == '134410630896061899'
        assert Path(request['entry']['path']) == SDK/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15SharedM4Build282.py'
        observer_path = C/'shared-m4-sdk282-auxiliary-observer-01/result.json'
        observer_owner_path = C/'shared-m4-sdk282-auxiliary-owner-01/result.json'
        observer, observer_owner = small(observer_path), small(observer_owner_path)
        assert observer_owner['finished'] and observer_owner['complete'] and utilities.natural(observer_owner['owned_job']) and observer_owner['observer'] == observer
        assert observer['finished'] and observer['complete'] and observer['build_owned_job_result'] == job and observer['observed_job'] == owned
        assert observer['processes_stopped'] is False and observer['job_limits_changed'] is False
        assert utilities.remaining_auxiliary_pids(job) == [5388]
        residual = next(r for r in observer['auxiliaries'] if r['pid'] == 5388)
        assert residual['creation_filetime'] == residual['same_handle_exit_times']['creation_filetime'] == '134410631102650554'
        assert residual['job_membership_verified'] and residual['query_handle_retained']
        expected = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\vctip.exe')
        assert os.path.samefile(residual['executable'], expected) and utilities.record(expected) == residual['image_record']
        assert int(residual['same_handle_exit_times']['exit_filetime']) > int(job['process_times']['exit_filetime'])
        inventory_path = base/'build-controller/native-inventory.stdout.log'
        assert inventory_path.stat().st_size <= 1024**2
        names, suite = set(), None
        for line in inventory_path.read_text(errors='strict').splitlines():
            if line and not line.startswith(' ') and line.split('#', 1)[0].strip().endswith('.'):
                suite = line.split('#', 1)[0].strip()[:-1]
            elif suite and line.startswith('  ') and line.strip():
                names.add(suite+'.'+line.strip().split()[0])
        required = recipe['expected_test_ids']
        assert len(required) == len(set(required)) == 296 and set(required) <= names
        reader_owner = small(C/'shared-m4-reader283-owner-01/result.json')
        proof = small(D/'Reviews/shared-m4-reader283-source-01/verification.json')
        assert reader_owner['finished'] and reader_owner['complete'] and utilities.natural(reader_owner['owned_job']) and reader_owner['verification'] == proof
        assert proof['complete'] and proof['source_tests'] == dict(tests_run=39, failures=0, errors=0, skipped=0)
        for row in proof['source_records']:
            body = git(CACHE, 'show', manifest['root_commit']+':'+row['path'])
            assert len(body) == row['bytes'] and hashlib.sha256(body).hexdigest() == row['sha256']
        original = D/'Runtime'/NAME
        full = utilities.inventory(original)
        projected = {name: ref for name, ref in full.items() if not (name.startswith('Lib.CMake/') and name.lower().endswith('.lib'))}
        assert projected and shutil.disk_usage(D).free >= 64*1024**3+sum(r['bytes'] for r in projected.values())
        assert not PROJECTION.exists() and PROJECTION.resolve().is_relative_to((D/'Runtime').resolve(strict=True))
        PROJECTION.mkdir()
        for name, ref in projected.items():
            target = PROJECTION/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original/name, target)
            assert record(target) == ref
        assert utilities.inventory(PROJECTION) == projected and utilities.inventory(original) == full and source_closure(SDK) == before
        cache = Path(r'C:\Projects\nmsdk-axone-builds')/NAME/'CMakeCache.txt'
        assert cache.is_file()
        evidence = [owner_path, controller_path, built_path, review/'result.json', review/'owned-process.json', review/'request.json',
                    observer_path, observer_owner_path, inventory_path, D/'Reviews/shared-m4-reader283-source-01/verification.json', cache]
        state.update(complete=True, producer_root=manifest['root_commit'], compiled_root=COMPILED, linked_required_inventory=296,
                     new_M4_declarations=80, source_tests_retained=39, runtime_projection=str(PROJECTION), runtime_files=projected,
                     runtime_file_count=len(projected), source_closure=before, residual_process=residual,
                     original_failure_preserved=True, evidence=[dict(path=str(p), **record(p)) for p in evidence],
                     admission_scope='completed_build_artifacts_and_byte_identical_runtime_projection_only',
                     new80_native_execution_admitted=False, new80_native_execution_performed=False)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(REVIEW/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    manifest = small(OWN/'source.json')
    assert record(__file__) == manifest['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_shared_m4_artifacts_readback_owner', finished=False, complete=False, models_executed=False)
    save(OWNER/'result.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'], output=D/'Reviews/shared-m4-artifacts283-job-01',
                         memory_bytes=3*1024**3, maximum_processes=16, maximum_wall_seconds=3600) as owned:
            result = owned.wait()
        state['owned_job'] = result
        proof = small(REVIEW/'verification.json')
        state['verification'] = dict(path=str(REVIEW/'verification.json'), **record(REVIEW/'verification.json'))
        assert utilities.natural(result) and proof['finished'] and proof['complete']
        state.update(complete=True, runtime_projection=proof['runtime_projection'], runtime_file_count=proof['runtime_file_count'])
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
