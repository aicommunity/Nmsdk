"""Read repaired closed build02 with separate wrapper and execution source roles.

No compiler, EXE listing, model, Native claim or runtime copying is performed.
Actual registration requires a later policy containing real closed build refs.
"""
import importlib.util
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
OWN = C/'p7-artifacts450-source-01'
OWNER = C/'p7-artifacts450-owner-01'
OUT = D/'Reviews/p7-artifacts450-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
EXECUTION_SDK = C.parent/'nmsdk-axone-sdks/4683d09e'
sys.path[:0] = [str(OWN), str(EXECUTION_SDK), str(EXECUTION_SDK/'Scripts/StructTrain/AxoneTimeLearner')]
from native_test_extension import argv, files, git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import build_flags, digest_json, file_record, runtime_content_identity, source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime

BUILD_RECORDS = ('base-source-before.json', 'build-plan.json', 'build-inputs.json', 'source-bridge.json',
    'extension-source-files.json', 'extension-source-origin.json', 'common-corpus-binding.json',
    'listing-source-plan.json', 'linked-inventory.json', 'linked-tests.stdout.log', 'linked-tests.stderr.log',
    'compiler-environment.json', 'compile-result.json', 'compile.rsp', 'link-result.json', 'link-inputs.rsp',
    'canonical-extension.obj')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref, maximum=1024**2):
    assert record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}
    return read(ref['path'], maximum)


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    packet = own['packet_verification']
    assert record(OWN/packet['name']) == {key:packet[key] for key in ('bytes','sha256')}
    checked = read(OWN/packet['name'])
    assert checked['complete'] and not checked['project_code_or_tests_executed'] and not checked['builds_or_models_executed']
    assert all(row['all_selected_objects_present'] and not row['alternates_or_remotes_used'] for row in checked['checks'])
    for package in own['packs']:
        path = OWN/package['name']; assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            result = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                stdin=stream, capture_output=True, creationflags=0x08000000)
        assert result.returncode == 0
    for row in own['files']:
        path = OWN/row['name']; assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_repaired_closed_full_P7_artifact_controller' and policy['schema_version'] == 1
    assert policy['actual_artifact_reading_allowed'] is True
    assert all(policy[key] is False for key in ('compiler_allowed', 'executable_invocation_allowed', 'models_allowed', 'native_execution_allowed'))
    assert policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=7200)
    qualified = policy['qualification']; owner, proof = bound(qualified['owner']), bound(qualified['proof'])
    assert owner['complete'] and owner['finished'] and natural(owner['owned_job']) and proof['complete']
    assert owner['verification'] == qualified['proof']
    assert proof['source_tests'] == dict(tests_run=9, failures=0, errors=0, skipped=0)
    assert proof['physical_closed_build_guard_AST_retained'] and proof['compiled_sdk_unchanged']
    assert proof['failed_build01_not_promoted'] and proof['unchanged_legacy_fixture_imported_without_suite']
    assert not proof['old_suites_repeated'] and not proof['actual_runtime_manifest_created']
    for name, ref in qualified['source_records'].items(): assert record(OWN/name) == ref
    return own, policy


def audit(own, policy):
    import full_bound_p7_repaired_artifacts as artifacts
    import full_bound_p7_build as full
    import p7_common_corpus as common
    import p7_build_listing as listing
    import native_test_extension as extension
    from runtime_backend_binding import check_windows_backend
    gate = artifacts.closed_build(policy['build_owner'], policy['build_worker_identity'], bound)
    proof = gate['build']; build = Path(str(artifacts.BUILD))
    assert set(policy['closed_build_records']) == set(BUILD_RECORDS)
    for name, ref in policy['closed_build_records'].items():
        assert Path(ref['path']) == build/name and record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}
    wrapper_own = bound(proof['wrapper_source_descriptor'])
    assert wrapper_own['root_commit'] == proof['wrapper_producer_root'] and wrapper_own['bin_commit'] == proof['wrapper_producer_bin']
    assert wrapper_own['entry_record'] == proof['wrapper_record']
    assert record(C/'build-full-p7448-04.py') == proof['wrapper_record']
    assert (C/'full-bound-p7411-source-04/protocol.json').read_bytes() == git(
        GIT, CACHE/'Bin', 'show', proof['wrapper_producer_bin']+':'+wrapper_own['policy_workspace_path'])
    # All original audit calls below consume the real execution source pair.
    old_own = dict(artifacts.EXECUTION)
    assert old_own == proof['execution_source'] == wrapper_own['execution_source']
    for ref in proof['actual_execution_sdk_records']:
        assert record(ref['path']) == {key:ref[key] for key in ('bytes','sha256')}
    resolved = read(D/'Reviews/full-bound-p7411-admission-02/resolved-build-policy.json')
    execution = C.parent/'nmsdk-axone-sdks'/proof['root_commit'][:8]
    before = source_closure(execution); base = source_closure(SDK)
    identity = full.execution_identity(old_own, before, base)
    assert identity == proof['execution_source_identity']
    assert base == read(build/'base-source-before.json')
    # These three interpreter/backend sources are the accepted unmodified versions.
    for name in ('runtime.py', 'process_runner.py', 'windows_process.py'):
        assert (execution/'Scripts/StructTrain/TimeLearner'/name).read_bytes() == (SDK/'Scripts/StructTrain/TimeLearner'/name).read_bytes()
    selected = extension.extension_sources(old_own, resolved, GIT, CACHE)
    scoped = read(build/'extension-source-files.json', 32*1024**2)
    from native_extension_sources import materialized
    assert materialized(selected, scoped['root']) == proof['compiled_test_source_origin'] == read(build/'extension-source-origin.json')
    scope = Path(proof['materialized_source_directory'])
    location = common.plan(old_own, resolved, selected, build)
    assert location['directory'] == scope
    source_inventory = common.inventory(location, scoped['root'], scoped['Bin'])
    assert source_inventory == proof['common_corpus'] == read(build/'common-corpus-binding.json')
    for family, repository, commit, prefixes in (
            ('root', CACHE, selected['cpp_root_commit'], ['Tests/Integration']),
            ('Bin', CACHE/'Bin', old_own['bin_commit'], common.SCOPES)):
        expected = {}
        for prefix in prefixes: expected.update(files(GIT, repository, commit, prefix))
        assert set(expected) == set(scoped[family])
        for name, row in expected.items():
            assert row['kind'] == 'blob' and row['mode'] in ('100644', '100755')
            path = scope/name if family == 'root' else scope/'Bin'/name
            import hashlib
            raw = path.read_bytes()
            assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == row['oid']
    planned = listing.plan(resolved['bound_p7_listing'], lambda name: (scope/name).read_bytes())
    assert listing.audit((build/'linked-tests.stdout.log').read_text(encoding='utf-8'), planned) == {
        key: value for key, value in read(build/'linked-inventory.json').items() if key != 'listing_record'}
    assert read(build/'linked-inventory.json')['listing_record'] == record(build/'linked-tests.stdout.log')
    inputs = read(build/'build-inputs.json')
    for path, ref in inputs['dependencies'].items(): assert record(path) == ref
    assert record(inputs['compiler']['path']) == {key: inputs['compiler'][key] for key in ('bytes', 'sha256')}
    assert record(inputs['vcvars']['path']) == {key: inputs['vcvars'][key] for key in ('bytes', 'sha256')}
    compile_result, link_result = read(build/'compile-result.json'), read(build/'link-result.json')
    assert compile_result == proof['compile_result'] and link_result == proof['link_result']
    assert compile_result['returncode'] == link_result['returncode'] == 0
    assert record(build/'compile.rsp') == compile_result['response']
    plan = read(build/'build-plan.json')
    artifacts.check_compiler_response(plan['compile_arguments'], (build/'compile.rsp').read_text(encoding='utf-8'))
    assert plan['compile_arguments'] == inputs['compile_arguments'] and plan['link_arguments'] == inputs['link_arguments']
    macros = [value for value in plan['compile_arguments'] if value.startswith('-DNMSDK_AXONE_CORPUS_ROOT=')]
    assert macros == ['-DNMSDK_AXONE_CORPUS_ROOT="'+scope.as_posix()+'"']
    runtime = build/'runtime'; exe = runtime/artifacts.EXE
    assert record(exe) == {key: proof['executable'][key] for key in ('bytes', 'sha256')}
    base_runtime = Path(resolved['base_runtime'])
    assets = {path.relative_to(base_runtime).as_posix(): record(path) for path in base_runtime.rglob('*')
              if path.is_file() and path.suffix.lower() == '.dll'}
    assets.update({name: record(base_runtime/name) for name in ('NeuroModelerConsole.ini', 'qt.conf')})
    actual = {path.relative_to(runtime).as_posix(): record(path) for path in runtime.rglob('*') if path.is_file()}
    roster = artifacts.runtime_members(assets, actual, record(exe))
    assert roster == policy['expected_runtime_inventory']
    flags = build_flags(Path(resolved['build'])/'CMakeCache.txt')
    flags.update(closed_build_proof_sha256=gate['proof']['sha256'], closed_build_owner_sha256=gate['owner']['sha256'],
        source_corpus_inventory_sha256=policy['closed_build_records']['extension-source-files.json']['sha256'],
        linked_inventory_sha256=policy['closed_build_records']['linked-inventory.json']['sha256'],
        artifact_controller_sha256=record(__file__)['sha256'])
    backend = file_record(execution/'Scripts/StructTrain/TimeLearner/windows_process.py')
    manifest = artifacts.manifest(proof=proof, execution_closure=before, executable=file_record(exe),
        app_ini=file_record(runtime/'NeuroModelerConsole.ini'), compiler=file_record(Path(inputs['compiler']['path'])),
        libraries=[file_record(runtime/name) for name in sorted(assets) if name.lower().endswith('.dll')], backend=backend,
        flags=flags, auxiliary={'qt.conf': file_record(runtime/'qt.conf')},
        loader_environment=dict(PATH=str(runtime)+';'+str(GIT.parent)+r';C:\Windows\System32',
                                QT_PLUGIN_PATH=None, QT_QPA_PLATFORM='offscreen'),
        identity=runtime_content_identity, digest=digest_json)
    check_windows_backend(manifest, backend); verify_runtime(manifest)
    assert source_closure(execution) == before and source_closure(SDK) == base
    assert common.inventory(location, scoped['root'], scoped['Bin']) == source_inventory
    for ref in [*gate['records'], *policy['closed_build_records'].values()]:
        assert record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}
    assert {path.relative_to(runtime).as_posix(): record(path) for path in runtime.rglob('*') if path.is_file()} == roster
    save(OUT/'runtime.json', manifest)
    return dict(complete=True, producer_root=own['root_commit'], execution_source_identity=identity,
        build_wrapper_source=dict(artifacts.WRAPPER), build_execution_source=dict(artifacts.EXECUTION),
        successful_build_reused_without_compile=True,
        build_owner=gate['owner'], build_proof=gate['proof'], build_worker_identity=policy['build_worker_identity'],
        closed_build_records=policy['closed_build_records'], runtime_inventory=roster,
        runtime_manifest=dict(path=str(OUT/'runtime.json'), **record(OUT/'runtime.json')),
        runtime_fingerprint=manifest['runtime_fingerprint'], required_linked_ids=16751,
        materialized_git_blobs=len(scoped['root'])+len(scoped['Bin']), physical_inputs_rechecked=True,
        compiler_executed=False, executable_invoked=False, models_executed=False,
        loaded_files_not_yet_observed=True, consumed_header_trace_available=False,
        native_execution_allowed=False, scientific_P7_admitted=False, actual1plus10_still_required=True)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, executable_invoked=False, models_executed=False,
                 native_execution_allowed=False, scientific_P7_admitted=False)
    try:
        own, policy = declaration(); state = audit(own, policy)
    except Exception:
        state['complete'] = False; state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'p7-artifacts450-job-01', memory_bytes=2*1024**3,
                         maximum_processes=16, maximum_wall_seconds=7200) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
