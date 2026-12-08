"""Read accepted scoped3TU Store394 build and form backend-bound runtime.

Never invoke compiler, linked EXE, test body, Train, Cal or prior controller.
This is artifact admission only; Store5 requires separate closed23 accounting.
"""
import hashlib
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'store-artifacts397-source-01'
OWNER = C/'store-artifacts397-owner-01'
OUT = D/'Reviews/store-artifacts397-01'
BUILD = D/'Reviews/arbor-store394-build-01'
BUILD_SOURCE = C/'arbor-store394-source-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB, GIB = 1024**2, 1024**3
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0',
                  PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import files, git, read, record, save
from runtime_backend_binding import check_windows_backend
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.runtime import build_flags, digest_json, file_record, runtime_content_identity, source_closure

TU = dict(core='Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborThresholdCalibration.cpp',
          store='Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborObservationStore.cpp',
          native='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp')
OBJECTS = dict(core='joint-calibration.obj', store='observation-store.obj', native='native-probe.obj')


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def ref(path):
    return dict(path=str(path), **record(path))


def bound(reference, maximum=MIB):
    assert record(reference['path']) == {key: reference[key] for key in ('bytes', 'sha256')}
    return read(reference['path'], maximum)


def declaration():
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']
        assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']),
                                   'index-pack', '--stdin'], stdin=stream,
                                  capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    assert Path(__file__).read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+own['workspace_path'])
    for row in own['files']:
        assert record(OWN/row['name']) == {key: row[key] for key in ('bytes', 'sha256')}
        assert (OWN/row['name']).read_bytes() == git(GIT, CACHE, 'show',
            own['root_commit']+':'+row['workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show',
        own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_closed_store_runtime_artifact_admission_protocol' and policy['schema_version'] == 1
    assert policy['native_execution_allowed'] is False and policy['compiler_execution_allowed'] is False
    assert policy['limits'] == dict(memory_bytes=2*GIB, maximum_processes=16, maximum_wall_seconds=1800)
    assert record(OWN/'native_test_extension.py') == policy['qualified_helper']
    assert policy['store5_requires_first23_closed_accounting'] is True
    return own, policy


def materialized(source, policy):
    expected = {}
    design = [(CACHE, source['root_commit'], 'Tests/Integration', '')]
    design += [(CACHE/'Libraries/Nmsdk-PulseLib', source['pulse_commit'], name, 'Libraries/Nmsdk-PulseLib/')
               for name in ('Core/TimeLearner/AxoneArborThresholdCalibration.cpp',
                            'Core/TimeLearner/AxoneArborThresholdCalibration.h',
                            'Core/TimeLearner/AxoneArborObservationStore.cpp',
                            'Core/TimeLearner/AxoneArborObservationStore.h')]
    design += [(CACHE/'Bin', source['bin_commit'], name, 'Bin/') for name in policy['corpus_scopes']]
    for repository, commit, prefix, destination in design:
        for name, entry in files(GIT, repository, commit, prefix).items():
            assert entry['kind'] == 'blob' and entry['mode'] in ('100644', '100755')
            key = destination+name
            assert key not in expected and '..' not in Path(key).parts and not Path(key).is_absolute()
            expected[key] = entry['oid']
    observed = read(BUILD/'materialized-source.json', 8*MIB)
    assert len(expected) == 228 and set(observed) == set(expected)
    scope = BUILD/'source'
    for name, oid in expected.items():
        path = scope/name
        assert path.stat().st_size <= 16*MIB and not path.is_symlink()
        raw = path.read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == oid
        assert record(path) == observed[name], 'materialized_bytes_changed:'+name
    assert {p.relative_to(scope).as_posix() for p in scope.rglob('*') if p.is_file()} == set(expected)
    return len(expected)


def headers():
    inputs = read(BUILD/'consumed-header-inputs.json', 8*MIB)
    assert type(inputs) is dict and 1 <= len(inputs) <= 8192
    for name, expected in inputs.items():
        assert Path(name).is_absolute() and record(name) == expected
    union = set()
    for stem, source in TU.items():
        dependency = BUILD/(stem+'-dependencies.json')
        summary = read(BUILD/(stem+'-consumed-headers.json'))
        assert record(dependency) == summary['dependencies_record']
        data = read(dependency, 16*MIB)
        assert data['Version'] in ('1.0', '1.1', '1.2')
        data = data['Data']
        assert Path(data['Source']).resolve() == (BUILD/'source'/source).resolve()
        assert not data.get('ImportedModules') and not data.get('ImportedHeaderUnits')
        consumed = {str(Path(p).resolve(strict=True)) for p in data['Includes']}
        assert 1 <= len(consumed) <= 4096 and len(consumed) == summary['header_count']
        assert sum(summary['by_kind'].values()) == len(consumed)
        union.update(consumed)
    assert union == set(inputs)
    return len(inputs)


def audit(own, policy):
    owner = bound(policy['build_owner'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
    assert owner['verification'] == policy['build_proof']
    proof = bound(policy['build_proof'])
    assert proof['kind'] == 'axone_durable_arbor_observation_scoped_build'
    for key in ('complete', 'finished', 'base_tracked_source_closure_unchanged', 'carried_inputs_unchanged',
                'consumed_headers_rechecked', 'new_executable_linked', 'changed_native_probe_TU_compiled',
                'new_joint_calibration_object_compiled', 'new_observation_store_object_compiled'):
        assert proof[key] is True, key
    for key in ('models_executed', 'test_bodies_executed', 'training_performed',
                'calibration_performed', 'full_P8_accepted', 'full_current_sdk_rebuilt'):
        assert proof[key] is False, key
    assert proof['producer_root'] == policy['compiled_test_root']
    assert proof['pulse_commit'] == policy['compiled_test_pulse']
    assert proof['bin_commit'] == policy['compiled_test_bin']
    assert proof['compiled_base_root'] == policy['compiled_base_root']
    source = bound(policy['build_descriptor'])
    for key, field in (('root_commit', 'compiled_test_root'), ('pulse_commit', 'compiled_test_pulse'),
                       ('bin_commit', 'compiled_test_bin')):
        assert source[key] == policy[field]
    raw = git(GIT, CACHE/'Bin', 'show', source['bin_commit']+':'+policy['build_protocol_workspace_path'])
    assert (BUILD_SOURCE/'protocol.json').read_bytes() == raw
    original_policy = read(BUILD_SOURCE/'protocol.json')
    assert original_policy['test_ids'] == policy['expected_test_ids']
    assert len(policy['expected_test_ids']) == len(set(policy['expected_test_ids'])) == 5
    assert proof['actual_required_linked_ids'] == 5
    inventory = read(BUILD/'linked-inventory.json')
    assert inventory['test_bodies_executed'] is False
    assert len(inventory['test_ids']) == 5 and sorted(inventory['test_ids']) == sorted(policy['expected_test_ids'])
    assert read(BUILD/'linked-tests-result.json')['returncode'] == 0
    for stem, obj in OBJECTS.items():
        result = read(BUILD/('compile-'+stem+'-result.json'))
        assert result == proof['compile_results'][stem] and result['returncode'] == 0
        assert record(BUILD/('compile-'+stem+'.rsp')) == result['response']
        assert (BUILD/obj).stat().st_size > 0
    assert read(BUILD/'link-result.json') == proof['link_result'] and proof['link_result']['returncode'] == 0
    before = source_closure(SDK)
    carried = read(BUILD/'carried-inputs.json')
    assert carried['base_source'] == before and before['root']['head'] == policy['compiled_base_root']
    base_inputs = bound(original_policy['accepted_base_extension']['inputs'])
    assert carried['dependencies'] == base_inputs['dependencies'] and len(carried['dependencies']) == 124
    for path, expected in carried['dependencies'].items():
        assert record(path) == expected
    compiler = base_inputs['compiler']
    assert record(compiler['path']) == {key: compiler[key] for key in ('bytes', 'sha256')}
    source_count, header_count = materialized(source, original_policy), headers()
    runtime = BUILD/'runtime'
    exe = runtime/'Test_PulseLib_StorageComponents.exe'
    assert proof['executable'] == ref(exe)
    base_runtime = Path(original_policy['base_runtime'])
    assets = {p.relative_to(base_runtime).as_posix(): record(p)
              for p in base_runtime.rglob('*') if p.is_file() and p.suffix.lower() == '.dll'}
    assert 1 <= len(assets) <= 128 and any(Path(p).name.lower() == 'qt5core.dll' for p in assets)
    assets.update({name: record(base_runtime/name) for name in ('NeuroModelerConsole.ini', 'qt.conf')})
    for name, expected in assets.items():
        assert record(runtime/name) == expected
    assert {p.relative_to(runtime).as_posix() for p in runtime.rglob('*') if p.is_file()} == set(assets)|{exe.name}
    backend = file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py')
    flags = build_flags(Path(original_policy['build'])/'CMakeCache.txt')
    flags.update(role='axon_durable_observation_store_scoped_extension',
                 compiled_test_root=policy['compiled_test_root'], compiled_test_pulse=policy['compiled_test_pulse'],
                 compiled_test_bin=policy['compiled_test_bin'], full_current_sdk_rebuilt='false',
                 closed_build_owner_sha256=policy['build_owner']['sha256'],
                 closed_build_proof_sha256=policy['build_proof']['sha256'],
                 materialized_source_index_sha256=record(BUILD/'materialized-source.json')['sha256'],
                 consumed_header_index_sha256=record(BUILD/'consumed-header-inputs.json')['sha256'],
                 windows_backend_sha256=backend['sha256'], admission_controller_sha256=record(__file__)['sha256'])
    manifest = dict(schema_version=2, source_closure=before, windows_source_root=str(SDK),
                    executable=file_record(exe), app_ini=file_record(runtime/'NeuroModelerConsole.ini'),
                    compiler=file_record(Path(compiler['path'])), build_flags=flags,
                    resolved_libraries=[file_record(runtime/p) for p in sorted(assets) if p.lower().endswith('.dll')],
                    loaded_process_files=None, windows_backend=backend,
                    loader_environment=dict(PATH=str(runtime)+';'+str(GIT.parent)+r';C:\Windows\System32',
                                            QT_PLUGIN_PATH=None, QT_QPA_PLATFORM='offscreen'))
    manifest['runtime_identity'] = runtime_content_identity(manifest)
    manifest['runtime_fingerprint'] = digest_json(manifest['runtime_identity'])
    verify_runtime(manifest)
    check_windows_backend(manifest, backend)
    assert source_closure(SDK) == before
    bound(policy['build_owner'])
    bound(policy['build_proof'])
    save(OUT/'runtime.json', manifest)
    names = ['verification.json', 'materialized-source.json', 'carried-inputs.json', 'consumed-header-inputs.json',
             'build-plan.json', 'compiler-templates.json', 'linked-inventory.json', 'linked-tests.stdout.log',
             'link-result.json', 'link-inputs.rsp']
    for stem, obj in OBJECTS.items():
        names.extend([stem+'-dependencies.json', stem+'-consumed-headers.json',
                      'compile-'+stem+'-result.json', 'compile-'+stem+'.rsp', obj])
    return dict(kind='axone_closed_store_runtime_artifact_admission', complete=True, producer_root=own['root_commit'],
                **{key: policy[key] for key in ('compiled_base_root', 'compiled_test_root', 'compiled_test_pulse', 'compiled_test_bin')},
                build_owner=policy['build_owner'], build_proof=policy['build_proof'],
                build_descriptor=policy['build_descriptor'], actual_build_attempt='arbor-store394-build-01',
                artifacts={name: ref(BUILD/name) for name in names}, materialized_git_blobs=source_count,
                carried_inputs=124, consumed_headers=header_count, runtime_assets=assets, executable=ref(exe),
                runtime_manifest=ref(OUT/'runtime.json'), runtime_fingerprint=manifest['runtime_fingerprint'],
                required_linked_ids=policy['expected_test_ids'], backend_contract_checked=True,
                physical_inputs_rechecked=True, base_sdk_unchanged=True, successful_compiler_repeated=False,
                compiler_executed=False, executable_invoked=False, models_executed=False, test_bodies_executed=False,
                native_execution_allowed=False, first_native_claim_created=False, full_P8_accepted=False,
                store5_requires_first23_closed_accounting=True,
                next_step='Independent closed23 accounting, then publish and qualify one separate Store5 Native recipe.')


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_closed_store_runtime_artifact_admission', complete=False,
                 compiler_executed=False, executable_invoked=False, models_executed=False,
                 native_execution_allowed=False, full_P8_accepted=False)
    try:
        own, policy = declaration()
        state = audit(own, policy)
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
    state = dict(kind='axone_store_artifacts397_owner', complete=False, models_executed=False,
                 native_execution_allowed=False, successful_compiler_repeated=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'store-artifacts397-job-01', memory_bytes=2*GIB,
                         maximum_processes=16, maximum_wall_seconds=1800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = ref(OUT/'verification.json')
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
