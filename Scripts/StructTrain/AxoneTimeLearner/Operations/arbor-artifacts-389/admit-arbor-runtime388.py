"""Read a naturally closed first build; never compile or execute its EXE.

Source preparation only until separately deployed and qualified on .15.
The output manifest is an artifact description, not permission to run Native23.
No historical Reports scan, model retry, source rewrite or archive cleanup.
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
OWN = C/'arbor-artifacts389-source-01'
OWNER = C/'arbor-artifacts389-owner-01'
OUT = D/'Reviews/arbor-artifacts389-01'
BUILD_OUT = D/'Reviews/arbor-codegen388-build-01'
BUILD_OWN = C/'arbor-runtime380-source-01'
BUILD_OWNER = C/'arbor-codegen388-owner-01/result.json'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0',
                  PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import files, git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import (build_flags, digest_json, file_record,
                                                    runtime_content_identity, source_closure)
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref, maximum=1024**2):
    assert record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}
    return read(ref['path'], maximum)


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
    for row in own['files']:
        assert record(OWN/row['name']) == {key: row[key] for key in ('bytes', 'sha256')}
        assert (OWN/row['name']).read_bytes() == git(GIT, CACHE, 'show',
            own['root_commit']+':'+row['workspace_path'])
    assert Path(__file__).read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+own['workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show',
        own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_closed_arbor_runtime_artifact_admission_protocol'
    assert policy['schema_version'] == 1 and not policy['native_execution_allowed']
    assert policy['models_executed'] is False and policy['compiler_execution_allowed'] is False
    assert policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=1800)
    assert record(OWN/'native_test_extension.py') == policy['qualified_helper']
    return own, policy


def checked_collection(path, maximum, minimum=1):
    rows = read(path, 8*1024**2)
    assert type(rows) is dict and minimum <= len(rows) <= maximum
    for name, expected in rows.items():
        assert Path(name).is_absolute() and record(name) == expected, 'physical_input_changed:'+name
    return rows


def materialized(own, old_policy):
    scope = BUILD_OUT/'source'
    expected = {}
    design = [(CACHE, own['root_commit'], 'Tests/Integration', '')]
    design += [(CACHE/'Libraries/Nmsdk-PulseLib', own['pulse_commit'], name, 'Libraries/Nmsdk-PulseLib/')
               for name in ('Core/TimeLearner/AxoneArborThresholdCalibration.cpp',
                            'Core/TimeLearner/AxoneArborThresholdCalibration.h')]
    design += [(CACHE/'Bin', own['bin_commit'], name, 'Bin/') for name in old_policy['corpus_scopes']]
    for repository, commit, prefix, destination in design:
        for name, entry in files(GIT, repository, commit, prefix).items():
            assert entry['kind'] == 'blob' and entry['mode'] in ('100644', '100755')
            key = destination+name
            assert key not in expected and '..' not in Path(key).parts and not Path(key).is_absolute()
            expected[key] = entry['oid']
    observed = read(BUILD_OUT/'materialized-source.json', 8*1024**2)
    assert set(observed) == set(expected) and 1 <= len(observed) <= 10000
    for name, oid in expected.items():
        path = scope/name
        assert path.stat().st_size <= 16*1024**2 and not path.is_symlink()
        raw = path.read_bytes()
        # materialize uses Git archive bytes, with no checkout newline filters.
        digest = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        assert digest == oid and record(path) == observed[name], 'materialized_Git_blob_changed:'+name
    actual = {p.relative_to(scope).as_posix() for p in scope.rglob('*') if p.is_file()}
    assert actual == set(expected), 'materialized_source_namespace_changed'
    return len(expected)


def audit(own, policy):
    build_owner = read(BUILD_OWNER)
    assert build_owner['finished'] and build_owner['complete'] and natural(build_owner['owned_job'])
    proof_ref = build_owner['verification']
    assert Path(proof_ref['path']) == BUILD_OUT/'verification.json'
    proof = bound(proof_ref)
    for field in ('complete', 'new_joint_calibration_object_compiled', 'changed_native_probe_TU_compiled',
                  'new_executable_linked', 'base_tracked_source_closure_unchanged',
                  'carried_inputs_unchanged', 'consumed_headers_rechecked'):
        assert proof[field] is True, field
    for field in ('full_current_sdk_rebuilt', 'models_executed', 'test_bodies_executed',
                  'training_performed', 'calibration_performed', 'full_P8_accepted'):
        assert proof[field] is False, field
    assert proof['wrapper_producer_root'] == policy['build_wrapper_producer_root']
    assert proof['wrapper_record'] == policy['build_wrapper_record']
    wrapper_entry = C/'run-arbor-codegen388.py'
    assert record(wrapper_entry) == policy['build_wrapper_record']
    assert proof['cache_make_program_parser_corrected'] is True and proof['prior387_restarted'] is False
    assert proof['successful_prior_codegen_repeated'] is False
    assert proof['new_attempt_namespace'] is True and proof['original380_restarted'] is False
    assert proof['producer_root'] == policy['compiled_test_root']
    assert proof['pulse_commit'] == policy['compiled_test_pulse']
    assert proof['bin_commit'] == policy['compiled_test_bin']
    assert proof['compiled_base_root'] == policy['compiled_base_root']
    build_source = read(BUILD_OWN/'source.json')
    assert record(BUILD_OWN/'source.json') == policy['frozen_build_descriptor']
    for source_key, protocol_key in (('root_commit', 'compiled_test_root'), ('pulse_commit', 'compiled_test_pulse'),
                                     ('bin_commit', 'compiled_test_bin')):
        assert build_source[source_key] == policy[protocol_key]
    old_policy_raw = git(GIT, CACHE/'Bin', 'show',
        policy['compiled_test_bin']+':'+policy['build_protocol_workspace_path'])
    assert (BUILD_OWN/'protocol.json').read_bytes() == old_policy_raw
    old_policy = read(BUILD_OWN/'protocol.json')
    ids = policy['expected_test_ids']
    assert len(ids) == len(set(ids)) == 23 and ids == old_policy['test_ids']
    assert proof['actual_required_linked_ids'] == 23
    inventory = read(BUILD_OUT/'linked-inventory.json')
    assert inventory['test_bodies_executed'] is False and sorted(inventory['test_ids']) == sorted(ids)
    assert len(inventory['test_ids']) == 23
    assert read(BUILD_OUT/'linked-tests-result.json')['returncode'] == 0
    for stem, object_name in (('core', 'joint-calibration.obj'), ('native', 'native-probe.obj')):
        result = read(BUILD_OUT/('compile-'+stem+'-result.json'))
        assert result == proof['compile_results'][stem] and result['returncode'] == 0
        assert record(BUILD_OUT/('compile-'+stem+'.rsp')) == result['response']
        assert (BUILD_OUT/object_name).stat().st_size > 0
    assert read(BUILD_OUT/'link-result.json') == proof['link_result']
    assert proof['link_result']['returncode'] == 0
    before = source_closure(SDK)
    carried = read(BUILD_OUT/'carried-inputs.json')
    assert before == carried['base_source'] and before['root']['head'] == policy['compiled_base_root']
    base_inputs = bound(old_policy['accepted_base_extension']['inputs'])
    assert carried['dependencies'] == base_inputs['dependencies'] and len(carried['dependencies']) == 124
    for name, expected in carried['dependencies'].items():
        assert record(name) == expected
    compiler = base_inputs['compiler']
    assert record(compiler['path']) == {key: compiler[key] for key in ('bytes', 'sha256')}
    source_count = materialized(build_source, old_policy)
    headers = checked_collection(BUILD_OUT/'consumed-header-inputs.json', 8192)
    union = set()
    for stem, source in (('core', 'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborThresholdCalibration.cpp'),
                         ('native', 'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp')):
        dependency = BUILD_OUT/(stem+'-dependencies.json')
        summary = read(BUILD_OUT/(stem+'-consumed-headers.json'))
        assert record(dependency) == summary['dependencies_record']
        data = read(dependency, 16*1024**2)
        assert data['Version'] in ('1.0', '1.1', '1.2')
        data = data['Data']
        assert Path(data['Source']).resolve() == (BUILD_OUT/'source'/source).resolve()
        assert not data.get('ImportedModules') and not data.get('ImportedHeaderUnits')
        consumed = {str(Path(p).resolve(strict=True)) for p in data['Includes']}
        assert 1 <= len(consumed) <= 4096 and len(consumed) == summary['header_count']
        assert sum(summary['by_kind'].values()) == len(consumed)
        union.update(consumed)
    assert union == set(headers), 'consumed_header_union_changed'
    runtime = BUILD_OUT/'runtime'
    exe = runtime/'Test_PulseLib_StorageComponents.exe'
    assert Path(proof['executable']['path']) == exe
    assert record(exe) == {key: proof['executable'][key] for key in ('bytes', 'sha256')}
    base_runtime = Path(old_policy['base_runtime'])
    assets = {p.relative_to(base_runtime).as_posix(): record(p)
              for p in base_runtime.rglob('*') if p.is_file() and p.suffix.lower() == '.dll'}
    assert assets and len(assets) <= 128 and any(Path(p).name.lower() == 'qt5core.dll' for p in assets)
    assets.update({name: record(base_runtime/name) for name in ('NeuroModelerConsole.ini', 'qt.conf')})
    for name, expected in assets.items():
        assert record(runtime/name) == expected
    actual = {p.relative_to(runtime).as_posix() for p in runtime.rglob('*') if p.is_file()}
    assert actual == set(assets)|{exe.name}, 'runtime_namespace_changed'
    flags = build_flags(Path(old_policy['build'])/'CMakeCache.txt')
    flags.update(role='axon_joint_calibration_own_feedback_scoped_extension',
                 compiled_test_root=policy['compiled_test_root'], compiled_test_pulse=policy['compiled_test_pulse'],
                 compiled_test_bin=policy['compiled_test_bin'], full_current_sdk_rebuilt='false',
                 closed_build_proof_sha256=proof_ref['sha256'],
                 closed_build_owner_sha256=record(BUILD_OWNER)['sha256'],
                 materialized_source_index_sha256=record(BUILD_OUT/'materialized-source.json')['sha256'],
                 consumed_header_index_sha256=record(BUILD_OUT/'consumed-header-inputs.json')['sha256'],
                 admission_controller_sha256=record(__file__)['sha256'])
    manifest = dict(schema_version=2, source_closure=before, windows_source_root=str(SDK),
                    executable=file_record(exe), app_ini=file_record(runtime/'NeuroModelerConsole.ini'),
                    compiler=file_record(Path(compiler['path'])), build_flags=flags,
                    resolved_libraries=[file_record(runtime/p) for p in sorted(assets) if p.lower().endswith('.dll')],
                    loaded_process_files=None, windows_backend=file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'),
                    loader_environment=dict(PATH=str(runtime)+';'+str(GIT.parent)+r';C:\Windows\System32',
                                            QT_PLUGIN_PATH=None, QT_QPA_PLATFORM='offscreen'))
    manifest['runtime_identity'] = runtime_content_identity(manifest)
    manifest['runtime_fingerprint'] = digest_json(manifest['runtime_identity'])
    verify_runtime(manifest)
    assert source_closure(SDK) == before
    save(OUT/'runtime.json', manifest)
    references = {name: dict(path=str(BUILD_OUT/name), **record(BUILD_OUT/name)) for name in (
        'verification.json', 'materialized-source.json', 'carried-inputs.json', 'consumed-header-inputs.json',
        'build-plan.json', 'compiler-templates.json', 'linked-inventory.json', 'linked-tests.stdout.log',
        'core-dependencies.json', 'native-dependencies.json', 'core-consumed-headers.json',
        'native-consumed-headers.json', 'compile-core-result.json', 'compile-native-result.json',
        'compile-core.rsp', 'compile-native.rsp', 'link-result.json', 'link-inputs.rsp',
        'joint-calibration.obj', 'native-probe.obj')}
    return dict(kind='axone_closed_arbor_runtime_artifact_admission', complete=True,
                producer_root=own['root_commit'], compiled_base_root=policy['compiled_base_root'],
                compiled_test_root=policy['compiled_test_root'], compiled_test_pulse=policy['compiled_test_pulse'],
                compiled_test_bin=policy['compiled_test_bin'], build_owner=dict(path=str(BUILD_OWNER), **record(BUILD_OWNER)),
                build_wrapper_producer_root=policy['build_wrapper_producer_root'],
                build_wrapper_record=policy['build_wrapper_record'],
                actual_build_attempt='arbor-codegen388-build-01', original380_restarted=False, prior387_restarted=False,
                artifacts=references, materialized_git_blobs=source_count,
                carried_inputs=124, consumed_headers=len(headers), runtime_assets=assets,
                executable=dict(path=str(exe), **record(exe)), runtime_manifest=dict(path=str(OUT/'runtime.json'), **record(OUT/'runtime.json')),
                runtime_fingerprint=manifest['runtime_fingerprint'], required_linked_ids=ids,
                physical_inputs_rechecked=True, base_sdk_unchanged=True, compiler_executed=False,
                executable_invoked=False, models_executed=False, test_bodies_executed=False,
                native_execution_allowed=False, first_native_claim_created=False, full_P8_accepted=False,
                next_step='Publish actual closed manifest records in a native recipe; qualify its non-model preflight before one first Native23 claim.')


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_closed_arbor_runtime_artifact_admission', complete=False,
                 compiler_executed=False, executable_invoked=False, models_executed=False,
                 native_execution_allowed=False, first_native_claim_created=False, full_P8_accepted=False)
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
    state = dict(kind='axone_arbor_artifacts389_owner', complete=False, models_executed=False,
                 native_execution_allowed=False, first_native_claim_created=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'arbor-artifacts389-job-01', memory_bytes=2*1024**3,
                         maximum_processes=16, maximum_wall_seconds=1800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
