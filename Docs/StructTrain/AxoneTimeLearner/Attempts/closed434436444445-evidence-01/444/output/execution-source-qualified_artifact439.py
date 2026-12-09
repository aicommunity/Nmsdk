"""Read genuinely closed43802 and bind its new backend/runtime; never replay."""
import ast
import ctypes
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
OWN = C/'p8-evaluation439-source-01'
OWNER = C/'p8-evaluation439-owner-01'
OUT = D/'Reviews/p8-evaluation439-artifacts-01'
BUILD = D/'Reviews/p8-evaluation438-build-02'
BUILD_SOURCE = C/'p8-evaluation438-source-02'
BUILD_OWNER = C/'p8-evaluation438-owner-02/result.json'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import files, git, read, record, save
from runtime_backend_binding import check_windows_backend
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.runtime import build_flags, digest_json, file_record, runtime_content_identity, source_closure

MIB = 1024**2
UNITS = dict(evaluation='Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborIndependentEvaluation.cpp',
             native='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp')


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and type(job['returncode']) is int and
            job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated'])


def ref(path): return dict(path=str(path), **record(path))


def bound(reference, maximum=MIB):
    assert record(reference['path']) == {key: reference[key] for key in ('bytes', 'sha256')}
    return read(reference['path'], maximum)


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    packet = own['packet_verification']; assert record(OWN/packet['name']) == {k: packet[k] for k in ('bytes', 'sha256')}
    checked = read(OWN/packet['name'])
    assert checked['complete'] and not checked['project_code_or_tests_executed'] and not checked['builds_or_models_executed']
    assert all(r['all_selected_objects_present'] and not r['alternates_or_remotes_used'] for r in checked['checks'])
    for package in own['packs']:
        path = OWN/package['name']; assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name']; assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', row.get('source_commit', own['root_commit'])+':'+row['workspace_path'])
        if path.suffix == '.py': ast.parse(path.read_bytes(), filename=str(path))
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_closed_P8_evaluation_runtime_artifact_admission' and policy['schema_version'] == 1
    assert not policy['compiler_allowed'] and not policy['executable_invocation_allowed'] and not policy['models_allowed']
    assert policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=7200)
    assert record(OWN/'native_test_extension.py') == policy['qualified_helper']
    return own, policy


def wait_original():
    """Query/synchronize the exact original publisher; no ownership/termination."""
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    windows = _Windows(); kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    open_process = kernel.OpenProcess
    open_process.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]; open_process.restype = ctypes.c_void_p
    handle = open_process(0x1000|0x100000, False, 17016)
    if not handle:
        assert BUILD_OWNER.is_file(), 'source_publisher_missing_without_terminal_owner'
        return
    try:
        identity = windows.identity(handle)
        if identity['creation_filetime'] != '134412950275518374':
            assert BUILD_OWNER.is_file(), 'source_pid_reused_without_terminal_owner'
            return
        save(OUT/'original-source-authority.json', dict(pid=17016, **identity,
            query_and_synchronize_only=True, source_repeated=False))
        while True:
            state = windows.wait(handle, 1000); assert state in (0, 258)
            if state == 0: break
    finally:
        windows.close(handle)
    assert BUILD_OWNER.is_file(), 'closed43802_without_terminal_owner'


def materialized(source, original_policy):
    expected = {}
    design = [(CACHE, source['root_commit'], 'Tests/Integration', ''),
              (CACHE/'Libraries/Nmsdk-PulseLib', source['pulse_commit'], 'Core', 'Libraries/Nmsdk-PulseLib/')]
    design += [(CACHE/'Bin', source['bin_commit'], scope, 'Bin/') for scope in original_policy['corpus_scopes']]
    for repository, commit, scope, prefix in design:
        for name, row in files(GIT, repository, commit, scope).items():
            assert row['kind'] == 'blob' and row['mode'] in ('100644', '100755')
            key = prefix+name; assert key not in expected
            expected[key] = row['oid']
    observed = read(BUILD/'materialized-source.json', 8*MIB)
    assert set(observed) == set(expected) and len(expected) >= 636
    scope = BUILD/'source'
    for name, oid in expected.items():
        path = scope/name
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        assert not path.is_symlink() and not path.is_junction() and path.stat().st_size <= 16*MIB
        raw = path.read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == oid
        assert record(path) == observed[name]
    assert {p.relative_to(scope).as_posix() for p in scope.rglob('*') if p.is_file()} == set(expected)
    return observed


def consumed_headers():
    inputs = read(BUILD/'consumed-header-inputs.json', 8*MIB)
    assert type(inputs) is dict and 1 <= len(inputs) <= 8192
    for name, value in inputs.items(): assert Path(name).is_absolute() and record(name) == value
    union = set()
    for stem, source in UNITS.items():
        dependency = BUILD/(stem+'-dependencies.json'); summary = read(BUILD/(stem+'-consumed-headers.json'))
        assert record(dependency) == summary['dependencies_record']
        data = read(dependency, 16*MIB); assert data['Version'] in ('1.0', '1.1', '1.2'); data = data['Data']
        assert Path(data['Source']).resolve() == (BUILD/'source'/source).resolve()
        assert not data.get('ImportedModules') and not data.get('ImportedHeaderUnits')
        current = {str(Path(path).resolve(strict=True)) for path in data['Includes']}
        assert 1 <= len(current) <= 4096 and len(current) == summary['header_count']
        assert sum(summary['by_kind'].values()) == len(current); union.update(current)
    assert union == set(inputs)
    return inputs


def audit(own, policy):
    owner_ref = ref(BUILD_OWNER); owner = bound(owner_ref)
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
    job = owner['owned_job']; assert job['process_times']['creation_filetime'] == '134412950277752537'
    assert job['job_name'] == 'Local\\AxoneWorker-4f97b0d5-7fc1-41ce-9860-84d222763597'
    proof_ref = owner['verification']; assert Path(proof_ref['path']) == BUILD/'verification.json'
    proof = bound(proof_ref)
    assert proof['kind'] == 'axone_P8_independent_evaluation_first_codegen_result'
    assert proof['complete'] and proof['finished'] and proof['compiler_executed']
    assert all(proof[key] is True for key in ('first_independent_evaluation_machine_code', 'changed_native_probe_TU_compiled',
        'new_executable_linked', 'base_sdk_unchanged', 'carried_inputs_unchanged', 'consumed_headers_rechecked'))
    assert all(proof[key] is False for key in ('models_executed', 'test_bodies_executed', 'training_performed',
        'calibration_performed', 'scientific_P8_accepted', 'old394_objects_recompiled', 'original429_syntax_repeated',
        'original429_whole_job_promoted'))
    assert all(type(proof[key]) is int and proof[key] == expected for key, expected in
        dict(compiled_units=2, carried394_object_count=90, linked_required_tests=27).items())
    source = bound(policy['build_descriptor'])
    for key, field, proof_key in (('root_commit', 'compiled_test_root', 'producer_root'),
                                 ('pulse_commit', 'compiled_test_pulse', 'pulse_commit'),
                                 ('bin_commit', 'compiled_test_bin', 'bin_commit')):
        assert source[key] == proof[proof_key] == policy[field]
    for row in source['files']:
        path = BUILD_SOURCE/row['name']
        assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', row.get('source_commit', source['root_commit'])+':'+row['workspace_path'])
    original_policy = read(BUILD_SOURCE/'protocol.json')
    assert record(BUILD_SOURCE/'protocol.json') == source['policy_record']
    assert (BUILD_SOURCE/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', source['bin_commit']+':'+source['policy_workspace_path'])
    assert original_policy['test_ids'] == policy['expected_test_ids']
    assert len(policy['expected_test_ids']) == len(set(policy['expected_test_ids'])) == 27
    listing = read(BUILD/'linked-inventory.json')
    assert listing['test_bodies_executed'] is False and sorted(listing['test_ids']) == sorted(policy['expected_test_ids'])
    assert read(BUILD/'linked-tests-result.json')['returncode'] == read(BUILD/'link-result.json')['returncode'] == 0
    plan = read(BUILD/'build-plan.json'); assert len(plan['object_inputs']) == 92 and len(plan['carried_object_records']) == 90
    assert plan['old394_objects_recompiled'] is False and plan['models_allowed'] is False
    for path, value in plan['carried_object_records'].items(): assert record(path) == value
    for stem, relative in UNITS.items():
        item = read(BUILD/(stem+'-object.json'))
        assert item == proof['compiled_objects'][stem] and item['compile_result']['returncode'] == 0
        assert item['source'] == ref(BUILD/'source'/relative)
        assert record(item['object']['path']) == {k: item['object'][k] for k in ('bytes', 'sha256')}
        assert item['object']['path'] in plan['object_inputs']
        result = read(BUILD/('compile-'+stem+'-result.json')); assert result == item['compile_result']
        assert item['compiler'] == original_policy['compiler_record']
        assert record(BUILD/('compile-'+stem+'.rsp')) == result['response']
        assert (BUILD/('compile-'+stem+'.rsp')).read_text(encoding='utf-8').replace('\r\n', '\n') == subprocess.list2cmdline(plan['compile_arguments'][stem][1:])+'\n'
    before = source_closure(SDK); assert before['root']['head'] == proof['compiled_base_root'] == policy['compiled_base_root']
    assert all(before[name]['head'] == sha for name, sha in original_policy['compiled_submodule_heads'].items())
    carried = bound(original_policy['carried394_inputs'])
    for path, value in carried['dependencies'].items(): assert record(path) == value
    sources, headers = materialized(source, original_policy), consumed_headers()
    runtime = BUILD/'runtime'; exe = runtime/'Test_PulseLib_StorageComponents.exe'
    assert proof['executable'] == ref(exe) == read(BUILD/'linked-executable.json')['executable']
    base_runtime = D/'Reviews/arbor-store394-build-01/runtime'
    assets = {path.relative_to(base_runtime).as_posix(): record(path) for path in base_runtime.rglob('*') if path.is_file() and path.suffix.lower() == '.dll'}
    assert 1 <= len(assets) <= 128 and any(Path(name).name.lower() == 'qt5core.dll' for name in assets)
    assets.update({name: record(base_runtime/name) for name in ('NeuroModelerConsole.ini', 'qt.conf')})
    for name, value in assets.items(): assert record(runtime/name) == value
    assert {p.relative_to(runtime).as_posix() for p in runtime.rglob('*') if p.is_file()} == set(assets)|{exe.name}
    backend = file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py')
    compiler = Path(original_policy['compiler']); assert record(compiler) == original_policy['compiler_record']
    templates = read(BUILD/'compiler-templates.json')
    assert templates['commands'] == bound(original_policy['carried394_templates'])['commands']
    assert record(Path(original_policy['build'])/'CMakeCache.txt') == templates['cache_record']
    flags = build_flags(Path(original_policy['build'])/'CMakeCache.txt')
    flags.update(role='axon_independent_evaluation_scoped_extension', compiled_test_root=source['root_commit'],
        compiled_test_pulse=source['pulse_commit'], compiled_test_bin=source['bin_commit'], full_current_sdk_rebuilt='false',
        carried394_object_count='90', new_codegen_units='2', closed_build_owner_sha256=owner_ref['sha256'],
        closed_build_proof_sha256=proof_ref['sha256'], materialized_source_index_sha256=record(BUILD/'materialized-source.json')['sha256'],
        consumed_header_index_sha256=record(BUILD/'consumed-header-inputs.json')['sha256'], windows_backend_sha256=backend['sha256'],
        qt_conf_sha256=assets['qt.conf']['sha256'], admission_controller_sha256=record(__file__)['sha256'])
    manifest = dict(schema_version=2, source_closure=before, windows_source_root=str(SDK),
        executable=file_record(exe), app_ini=file_record(runtime/'NeuroModelerConsole.ini'), compiler=file_record(compiler),
        build_flags=flags, resolved_libraries=[file_record(runtime/name) for name in sorted(assets) if name.lower().endswith('.dll')],
        loaded_process_files=None, windows_backend=backend, runtime_auxiliary_files={'qt.conf': file_record(runtime/'qt.conf')},
        loader_environment=dict(PATH=str(runtime)+';'+str(GIT.parent)+r';C:\Windows\System32', QT_PLUGIN_PATH=None, QT_QPA_PLATFORM='offscreen'))
    manifest['runtime_identity'] = runtime_content_identity(manifest)
    manifest['runtime_fingerprint'] = digest_json(manifest['runtime_identity'])
    verify_runtime(manifest); check_windows_backend(manifest, backend)
    assert source_closure(SDK) == before
    bound(owner_ref); bound(proof_ref)
    for name, value in assets.items(): assert record(runtime/name) == value
    save(OUT/'runtime.json', manifest)
    artifacts = ['verification.json', 'build-plan.json', 'materialized-source.json', 'consumed-header-inputs.json',
        'linked-executable.json', 'linked-inventory.json', 'link-result.json', 'link-inputs.rsp']
    for stem in UNITS: artifacts += [stem+'-object.json', stem+'-dependencies.json', stem+'-consumed-headers.json',
                                   'compile-'+stem+'-result.json', 'compile-'+stem+'.rsp']
    return dict(complete=True, producer_root=own['root_commit'], kind='axone_closed_P8_evaluation_runtime_artifact_admission',
        build_owner=owner_ref, build_proof=proof_ref, build_descriptor=policy['build_descriptor'],
        artifacts={name: ref(BUILD/name) for name in artifacts}, materialized_git_blobs=len(sources), consumed_headers=len(headers),
        runtime_assets=assets, executable=ref(exe), runtime_manifest=ref(OUT/'runtime.json'), runtime_fingerprint=manifest['runtime_fingerprint'],
        required_linked_ids=policy['expected_test_ids'], backend_contract_checked=True, qt_conf_bound_in_flags=True,
        base_sdk_unchanged=True, successful_compiler_repeated=False, compiler_executed=False, executable_invoked=False,
        models_executed=False, test_bodies_executed=False, native_execution_allowed=False, first_native_claim_created=False,
        scientific_P8_accepted=False, actual27_and_independent_reading_still_required=True)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, executable_invoked=False, models_executed=False,
                 scientific_P8_accepted=False, native_execution_allowed=False)
    try:
        own, policy = declaration(); wait_original(); state = audit(own, policy)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, native_execution_allowed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                output=C/'p8-evaluation439-job-01', **read(OWN/'protocol.json')['limits']) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = ref(OUT/'verification.json')
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
