"""Independently read closed440 once, without Native/compiler/model replay."""
import ast
from contextlib import closing
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import socket
import sqlite3
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'evaluation-reading441-source-01'
OWNER = C/'evaluation-reading441-owner-01'
OUT = D/'Reviews/evaluation-reading441-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']; assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    assert Path(__file__).read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+own['workspace_path'])
    for row in own['files']:
        path = OWN/row['name']; assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', row.get('source_commit', own['root_commit'])+':'+row['workspace_path'])
        if path.suffix == '.py':
            ast.parse(path.read_bytes(), filename=str(path))
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_closed_independent_evaluation27_physical_reader' and policy['schema_version'] == 1
    assert policy['models_allowed'] is policy['compiler_allowed'] is policy['automatic_native_retry_allowed'] is False
    assert policy['full_P8_accepted'] is False and policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=1800)
    assert policy['native_pid'] == 18420 and policy['native_creation_filetime'] == '134412976935165062'
    assert policy['expected_mutation_controls'] == 6 and len(policy['physical_cases']) == 9
    return own, policy


def archive_primitives():
    # Compile only these eight original AST bodies, without importing unrelated
    # Store5 readers. Their closure consists solely of the explicit stdlib names.
    raw = (OWN/'qualified_archive_primitives.py').read_bytes()
    tree = ast.parse(raw)
    names = ('need', 'private', 'record', 'read', 'bound', 'member', 'snapshot', 'allocation')
    bodies = [next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name) for name in names]
    namespace = dict(closing=closing, hashlib=hashlib, json=json, Path=Path,
                     PurePosixPath=PurePosixPath, re=re, sqlite3=sqlite3)
    exec(compile(ast.Module(body=bodies, type_ignores=[]), str(OWN/'qualified_archive_primitives.py'), 'exec'), namespace)
    return namespace, names


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, finished=False, models_executed=False, compiler_executed=False,
        native_repeated=False, independent_physical_reading_complete=False, full_P8_accepted=False,
        classification_evaluated=False, scientific_P8_accepted=False, external_kernel_handle_retained_by_this_reader=False)
    try:
        own, policy = declaration(); before = source_closure(SDK)
        prefix = 'Scripts.StructTrain.AxoneTimeLearner.'
        for name in ('joint_calibration_observation', 'durable_arbor_store_reading',
                     'readiness21_closed_reading', 'scoped_native_process_reading', 'independent_evaluation_case_reading'):
            load(prefix+name, OWN/(name+'.py'))
        cases = sys.modules[prefix+'independent_evaluation_case_reading']
        retained = sys.modules[prefix+'readiness21_closed_reading']
        scoped = sys.modules[prefix+'scoped_native_process_reading']
        archive, primitives = archive_primitives(); bound = archive['bound']
        assert record(policy['original_controller']['path']) == {k:policy['original_controller'][k] for k in ('bytes','sha256')}
        controller = load('original_independent_evaluation440', Path(policy['original_controller']['path']))
        original, native = controller.declaration()
        assert original['root_commit'] == policy['native_producer_root'] and original['bin_commit'] == policy['native_producer_bin']
        manifest, corpus, _ = controller.artifacts(native)
        owner = bound(policy['native_owner']); result = bound(policy['native_proof'])
        assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and natural(owner['seal_job'])
        assert owner['quantity_settled'] and owner['verification'] == policy['native_proof']
        assert result['finished'] and result['complete'] and result['producer_root'] == original['root_commit']
        assert not result['full_P8_accepted'] and not result['independent_physical_reading_complete']
        seal = bound(owner['seal_verification']); assert seal['complete'] and seal['archive_fully_verified']
        assert seal['pointer'] == policy['native_pointer']
        controller.archive_sealer.root_identity(D, native['archive_id'])
        snap = archive['snapshot'](D, native, policy['native_pointer'])
        attempt = snap['attempt']
        assert archive['read'](attempt/'result.json') == result
        assert archive['read'](attempt/'whole-worker-job.json') == owner['owned_job']
        for name in ('source.json', 'protocol.json', 'native_test_extension.py', 'archive_sealer.py', 'runtime_backend_binding.py'):
            assert (attempt/('execution-source-'+name)).read_bytes() == (controller.OWN/name).read_bytes()
        assert (attempt/'execution-source-run-evaluation-native440.py').read_bytes() == Path(controller.__file__).read_bytes()
        assert result['controller_record'] == record(controller.__file__)
        assert result['policy_record'] == record(controller.OWN/'protocol.json')
        assert archive['read'](attempt/'source-protocol.json') == native
        claim = bound(policy['permanent_claim'])
        assert archive['read'](attempt/'first-native-claim.json') == claim
        assert claim['producer_root'] == original['root_commit'] and claim['expected_test_ids'] == native['expected_test_ids']
        assert claim['artifact_proof'] == native['artifact_proof'] and claim['runtime_fingerprint'] == manifest['runtime_fingerprint']
        quantity = archive['allocation'](D, native, snap['pointer'], result['capacity_ticket'])
        gate = attempt/'native-gate'; process_dir = gate/'process'
        process = archive['read'](process_dir/'result.json')
        identity = archive['read'](process_dir/'owned-process.json')
        request = archive['read'](process_dir/'request.json')
        specification = archive['read'](gate/'specification.json')
        assert specification == archive['read'](attempt/'gate-specification.json')
        process_binding = scoped.audit_process_binding(process, identity, request, specification, manifest,
            expected_test_ids=native['expected_test_ids'], expected_pid=policy['native_pid'],
            expected_creation_filetime=policy['native_creation_filetime'], gate_directory=str(gate), source_root=str(SDK),
            runtime_manifest_path=native['runtime_manifest']['path'], native_limits=native['native_limits'])
        capture = retained.capture_binding(process, identity, archive['read'](process_dir/'capture-ready.json'),
            archive['read'](process_dir/'capture-ack.json'), archive['read'](process_dir/'boundary-loaded-files.json'),
            archive['read'](process_dir/'loaded-files.json'), manifest)
        junit = retained.junit_reading(gate/'native.xml', native['expected_test_ids'], audit_junit)
        engineering = retained.engineering_acceptance(result, process_binding, capture, junit)
        state.update(process=process_binding, capture=capture, junit=junit, engineering_execution=engineering,
                     allocation=quantity, archive_files=len(snap['files']), archive_bytes=snap['total_bytes'])
        physical_ids = native['test_groups']['physical_independent_evaluation']
        assert physical_ids == list(policy['physical_cases'])
        native_root = gate/'native'
        assert {p.name for p in native_root.iterdir()} == {'AxoneNativeProbe'}
        assert {p.name for p in (native_root/'AxoneNativeProbe').iterdir()} == {name.split('.')[1] for name in physical_ids}
        rows = []
        for test_id, spec in policy['physical_cases'].items():
            row = dict(test_id=test_id, complete=False)
            try:
                row.update(physical=cases.audit_case(native_root/'AxoneNativeProbe'/test_id.split('.')[1], policy['engineering_design'], spec), complete=True)
            except Exception:
                row['error'] = traceback.format_exc()
            rows.append(row)
        state['physical_cases'] = rows
        source = native_root/'AxoneNativeProbe/TwoRecipientsCaptureFullPacketsWithoutThresholdEdits'
        first = cases.load(source/'evaluation-summary.json')['journal'][0]['window_reference']
        packet = cases.values(source/'evaluation-store', first)
        controls = cases.mutation_controls(cases.raw_file(source/'evaluation-window0.csv', 8*1024**2), packet,
                                          cases.requests(policy['engineering_design'], 2, 'IndependentTest', 0))
        save(OUT/'mutation-controls.json', controls)
        assert len(controls['controls']) == policy['expected_mutation_controls']
        after = archive['snapshot'](D, native, policy['native_pointer'])
        assert after['files'] == snap['files'] and source_closure(SDK) == before
        checked_manifest, checked_corpus, _ = controller.artifacts(native)
        assert checked_manifest == manifest and checked_corpus == corpus
        available = all(row['complete'] for row in rows)
        state.update(complete=available, independent_physical_reading_complete=available,
            engineering_gate_accepted=available and engineering['engineering_gate_accepted'],
            immutable_archive_checked_twice=True, original_controller_and_qualified_archive_AST_bound=True,
            unchanged_archive_primitives=list(primitives), base_sdk_unchanged=True, producer_root=own['root_commit'],
            pure_design_cases=18, declared_physical_cases=9,
            mutation_controls=dict(path=str(OUT/'mutation-controls.json'), **record(OUT/'mutation-controls.json')))
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(complete=False, finished=False, models_executed=False, native_repeated=False, full_P8_accepted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                output=C/'evaluation-reading441-job-01', **read(OWN/'protocol.json')['limits']) as owned:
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
