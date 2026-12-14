"""Preserve closed pre-create failure391 and bind backend metadata to EXE388.

No compiler, EXE, model, prior controller or previous Native is executed here.
Only a fresh manifest/proof is written; original receipts remain immutable.
"""
import ast
import copy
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
OWN = C/'arbor-backend395-source-03'
OWNER = C/'arbor-backend395-owner-03'
OUT = D/'Reviews/arbor-backend395-03'
FAILED = D/'NativeChecks/joint-cal-own-feedback23-9475c9f5-n15-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB, GIB = 1024**2, 1024**3
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0',
                  PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import git, read, record, save
from runtime_backend_binding import check_windows_backend
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.runtime import digest_json, file_record, runtime_content_identity, source_closure


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref, maximum=MIB):
    assert record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}
    return read(ref['path'], maximum)


def reference(path):
    return dict(path=str(path), **record(path))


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
    assert policy['kind'] == 'axone_backend_runtime_metadata_projection_protocol'
    assert policy['schema_version'] == 3 and not policy['native_execution_allowed']
    assert not policy['compiler_execution_allowed'] and not policy['old_native_retry_allowed']
    assert policy['limits'] == dict(memory_bytes=2*GIB, maximum_processes=16, maximum_wall_seconds=1800)
    assert record(OWN/'native_test_extension.py') == policy['qualified_helper']
    return own, policy


def negative(policy, backend):
    owner = bound(policy['failed_owner'])
    assert owner['finished'] and not owner['complete'] and owner['quantity_settled']
    job = owner['owned_job']
    assert job['execution'] == 'process_error' and job['validity'] == 'valid' and job['returncode'] == 1
    assert job['all_processes_closed'] and not job['descendants_terminated']
    terminal = bound(policy['failed_terminal'])
    assert owner['verification'] == policy['failed_terminal']
    assert terminal['finished'] and not terminal['complete'] and terminal['native_launch_consumed']
    assert terminal['models_executed'] is None and 'native_process' not in terminal and 'gate' not in terminal
    assert terminal['error'].rstrip().endswith('EvidenceError: windows_backend_changed')
    claim = bound(policy['failed_claim'])
    assert record(FAILED/'first-native-claim.json') == record(policy['failed_claim']['path'])
    assert claim['attempt_id'] == FAILED.name and claim['automatic_native_retry_allowed'] is False
    seal = bound(policy['failed_seal_proof'])
    assert owner['seal_verification'] == policy['failed_seal_proof']
    assert natural(owner['seal_job']) and seal['complete'] and seal['archive_fully_verified']
    assert seal['pointer'] == policy['failed_archive_pointer']
    bound(policy['failed_archive_pointer'])
    gate = FAILED/'native-gate'
    assert {p.relative_to(gate).as_posix() for p in gate.rglob('*') if p.is_file()} == {
        'runtime.json', 'specification.json'}
    assert not (gate/'process').exists() and not (gate/'native.xml').exists()
    # native_gate creates this empty fixture directory before entering execute.
    assert {p.name for p in gate.iterdir() if p.is_dir()} == {'native'}
    assert list((gate/'native').iterdir()) == []
    assert record(gate/'runtime.json') == record(policy['original_runtime']['path'])
    source = SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'
    assert file_record(source) == backend
    tree = ast.parse(source.read_bytes())
    function, = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'execute']
    guards = [n for n in ast.walk(function) if isinstance(n, ast.Call) and
              isinstance(n.func, ast.Name) and n.func.id == 'require' and len(n.args) == 2 and
              isinstance(n.args[1], ast.Constant) and n.args[1].value == 'windows_backend_changed']
    expected = ast.parse("manifest.get('windows_backend') == backend and "
                         "manifest['build_flags'].get('windows_backend_sha256') == backend['sha256']",
                         mode='eval').body
    guard, = [node for node in guards if ast.dump(node.args[0]) == ast.dump(expected)]
    assert len(guards) == 2, 'frozen_backend_pre_and_post_guards'
    creation, = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and
                 isinstance(n.func, ast.Attribute) and n.func.attr == 'create_process']
    assert guard.lineno < creation.lineno
    assert all(node is guard or node.lineno > creation.lineno for node in guards)
    assert 'windows_process.py", line '+str(guard.lineno)+',' in terminal['error']
    return dict(kind='axone_closed_native391_precreate_failure_reading', complete=True,
                original_owner=policy['failed_owner'], original_terminal=policy['failed_terminal'],
                permanent_claim=policy['failed_claim'], closed_archive=policy['failed_archive_pointer'],
                backend=backend, failure_guard_line=guard.lineno, first_process_creation_line=creation.lineno,
                original_models_executed_remains_null=True, native_child_not_created=True,
                empty_native_fixture_directory_created_by_gate=True,
                test_bodies_executed=False, model_executed=False, original_attempt_repeated=False,
                original_claim_preserved=True, quantity_settled=True,
                proof_basis='Exact traceback at failing guard before sole create_process call, closed owning job, no process output directory.')


def audit(own, policy):
    prior_owner = bound(policy['prior_metadata_failure_owner'])
    prior_proof = bound(policy['prior_metadata_failure_proof'])
    assert prior_owner['finished'] and not prior_owner['complete']
    assert prior_owner['verification'] == policy['prior_metadata_failure_proof']
    assert prior_owner['owned_job']['all_processes_closed'] and not prior_owner['owned_job']['descendants_terminated']
    assert prior_owner['owned_job']['returncode'] == 1 and prior_proof['finished'] and not prior_proof['complete']
    assert "not (gate/'native').exists()" in prior_proof['error']
    prior2_owner = bound(policy['prior_metadata_failure02_owner'])
    prior2_proof = bound(policy['prior_metadata_failure02_proof'])
    assert prior2_owner['finished'] and not prior2_owner['complete']
    assert prior2_owner['verification'] == policy['prior_metadata_failure02_proof']
    assert prior2_owner['owned_job']['all_processes_closed'] and not prior2_owner['owned_job']['descendants_terminated']
    assert prior2_owner['owned_job']['returncode'] == 1 and prior2_proof['finished'] and not prior2_proof['complete']
    assert 'too many values to unpack' in prior2_proof['error']
    before = source_closure(SDK)
    original_owner = bound(policy['original_artifact_owner'])
    assert original_owner['finished'] and original_owner['complete'] and natural(original_owner['owned_job'])
    assert original_owner['verification'] == policy['original_artifact_proof']
    proof = bound(policy['original_artifact_proof'])
    assert proof['kind'] == 'axone_closed_arbor_runtime_artifact_admission' and proof['complete']
    assert proof['physical_inputs_rechecked'] and proof['base_sdk_unchanged']
    assert proof['runtime_manifest'] == policy['original_runtime']
    for field in ('compiler_executed', 'executable_invoked', 'models_executed',
                  'test_bodies_executed', 'native_execution_allowed', 'full_P8_accepted'):
        assert proof[field] is False
    original = bound(policy['original_runtime'])
    verify_runtime(original)
    assert before == original['source_closure']
    assert original['runtime_fingerprint'] == proof['runtime_fingerprint']
    for ref in proof['artifacts'].values():
        assert record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}
    for name in ('consumed-header-inputs.json',):
        rows = bound(proof['artifacts'][name], 8*MIB)
        assert 1 <= len(rows) <= 8192
        for path, expected in rows.items():
            assert record(path) == expected
    carried = bound(proof['artifacts']['carried-inputs.json'])
    assert len(carried['dependencies']) == 124
    for path, expected in carried['dependencies'].items():
        assert record(path) == expected
    backend = file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py')
    assert backend == original['windows_backend']
    assert backend['sha256'] == policy['backend_sha256']
    assert 'windows_backend_sha256' not in original['build_flags']
    # Real regression: generic verify_runtime accepted the original, whereas the
    # exact frozen backend condition rejects it before any Native can be created.
    try:
        check_windows_backend(original, backend)
    except ValueError as error:
        assert str(error) == 'windows_backend_changed'
    else:
        raise AssertionError('original_missing_backend_flag_must_be_rejected')
    failed = negative(policy, backend)
    save(OUT/'negative391-proof.json', failed)
    manifest = copy.deepcopy(original)
    manifest['build_flags']['windows_backend_sha256'] = backend['sha256']
    manifest['runtime_identity'] = runtime_content_identity(manifest)
    manifest['runtime_fingerprint'] = digest_json(manifest['runtime_identity'])
    assert manifest['runtime_fingerprint'] != original['runtime_fingerprint']
    assert check_windows_backend(manifest, backend) == backend
    verify_runtime(manifest)
    restored = copy.deepcopy(manifest)
    del restored['build_flags']['windows_backend_sha256']
    restored['runtime_identity'] = original['runtime_identity']
    restored['runtime_fingerprint'] = original['runtime_fingerprint']
    assert restored == original, 'projection_changed_more_than_backend_binding'
    assert source_closure(SDK) == before
    for key in ('failed_owner', 'failed_terminal', 'failed_claim', 'failed_seal_proof',
                'failed_archive_pointer', 'original_artifact_owner', 'original_artifact_proof', 'original_runtime'):
        bound(policy[key])
    save(OUT/'runtime.json', manifest)
    result = copy.deepcopy(proof)
    result.update(kind='axone_backend_bound_arbor_runtime_admission', producer_root=own['root_commit'],
                  original_artifact_proof=policy['original_artifact_proof'],
                  original_runtime=policy['original_runtime'], backend=backend,
                  metadata_only_projection=True, only_added_build_flag='windows_backend_sha256',
                  negative391_proof=reference(OUT/'negative391-proof.json'),
                  native391_child_not_created=True, failed_original_preserved=True,
                  runtime_manifest=reference(OUT/'runtime.json'),
                  runtime_fingerprint=manifest['runtime_fingerprint'],
                  backend_contract_checked=True, original_missing_flag_regression_rejected=True,
                  compiler_executed=False, executable_invoked=False, models_executed=False,
                  test_bodies_executed=False, native_execution_allowed=False,
                  prior_native_repeated=False, full_P8_accepted=False,
                  prior_metadata_failure_owner=policy['prior_metadata_failure_owner'],
                  prior_metadata_failure_proof=policy['prior_metadata_failure_proof'],
                  prior_metadata_failure02_owner=policy['prior_metadata_failure02_owner'],
                  prior_metadata_failure02_proof=policy['prior_metadata_failure02_proof'],
                  next_step='Publish a separate first-actual Native23 recipe, requiring this negative proof and exact backend contract before claim.')
    return result


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_backend_bound_arbor_runtime_admission', complete=False,
                 compiler_executed=False, executable_invoked=False, models_executed=False,
                 native_execution_allowed=False, prior_native_repeated=False, full_P8_accepted=False)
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
    state = dict(kind='axone_backend395_owner', complete=False, models_executed=False,
                 native_execution_allowed=False, prior_native_repeated=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'arbor-backend395-job-03', memory_bytes=2*GIB,
                         maximum_processes=16, maximum_wall_seconds=1800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = reference(OUT/'verification.json')
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
