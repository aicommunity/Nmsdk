"""Read the original Store5 bytes with a corrected typed-property envelope.

No Native, compiler, Train or old test suite is repeated. The original423
reading and its negative engineering gate remain immutable historical evidence.
"""
import ast
import importlib.util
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
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'store5-property430-source-01'
OWNER = C/'store5-property430-owner-01'
OUT = D/'Reviews/store5-property430-01'
OLD = C/'store5-closed423-source-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref):
    assert record(ref['path']) == {k: ref[k] for k in ('bytes', 'sha256')}
    return read(ref['path'])


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']; assert record(path) == {k: package[k] for k in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name']; assert record(path) == {k: row[k] for k in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
        if path.suffix == '.py': ast.parse(path.read_bytes(), filename=str(path))
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_original_store5_typed_property_reading' and policy['schema_version'] == 1
    assert policy['expected_tests'] == 6 and policy['models_allowed'] is False and policy['compiler_allowed'] is False
    assert policy['old_native_or_test_suites_repeated'] is False and policy['original423_gate_may_be_rewritten'] is False
    assert policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=1800)
    assert record(OWN/'original-input-recipe.json') == {k: policy['original_recipe_record'][k] for k in ('bytes', 'sha256')}
    assert (OWN/'original-input-recipe.json').read_bytes() == git(GIT, CACHE/'Bin', 'show',
        own['bin_commit']+':'+policy['original_recipe_workspace_path'])
    return own, policy


def without_identity(raw):
    value = ast.parse(raw)
    selected = [n for n in value.body if isinstance(n, ast.FunctionDef) and n.name == 'identity']
    assert len(selected) == 1
    value.body.remove(selected[0])
    return ast.dump(value, include_attributes=False)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, models_executed=False, compiler_executed=False, native_repeated=False,
        old_source_suites_repeated=False, original423_engineering_gate_accepted=False, full_P8_accepted=False)
    try:
        own, policy = declaration(); before = source_closure(SDK)
        owner = bound(policy['original_owner']); original_proof = bound(policy['original_proof'])
        old_reading = bound(policy['original_reading']); recipe = read(OWN/'original-input-recipe.json')
        assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
        assert owner['verification'] == policy['original_proof']
        assert original_proof['independent_reading_complete'] and original_proof['engineering_gate_accepted'] is False
        assert original_proof['reading'] == policy['original_reading'] and original_proof['recipe'] == policy['original_recipe_record']
        assert old_reading['engineering_gate_accepted'] is False
        errors = [r for r in old_reading['cases']['cases'] if not r['available_evidence_reading_complete']]
        assert len(errors) == 1 and errors[0]['reading_error'] == 'ValueError: durable_arbor_store_typed_soma_count'
        original = load('original_store5_operational423', C/'read-store5-closed423.py')
        _, old_policy, native, _, _ = original.declaration()
        assert bound(recipe['reader_policy']) == old_policy and bound(recipe['native_policy']) == native
        assert original.observer_binding(old_policy, sys.modules['Scripts.StructTrain.AxoneTimeLearner.store5_archive_reading']) == recipe['observer_binding']
        old_raw = (OLD/'durable_arbor_store_reading.py').read_bytes()
        new_raw = (OWN/'durable_arbor_store_reading.py').read_bytes()
        assert without_identity(old_raw) == without_identity(new_raw)
        prefix = 'Scripts.StructTrain.AxoneTimeLearner.'
        durable = load(prefix+'durable_arbor_store_reading', OWN/'durable_arbor_store_reading.py')
        # All other production reader bytes stay at their qualified original423 version.
        load(prefix+'durable_store_case_reading', OLD/'durable_store_case_reading.py')
        archive = load(prefix+'store5_archive_reading', OLD/'store5_archive_reading.py')
        tests = load(prefix+'test_durable_store_property_reading', OWN/'test_durable_store_property_reading.py')
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.DurableStorePropertyTests)
        with (OUT/'source-tests.log').open('x', encoding='utf-8') as stream:
            checked = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        state['source_tests'] = dict(tests_run=checked.testsRun, failures=len(checked.failures), errors=len(checked.errors), skipped=len(checked.skipped))
        assert state['source_tests'] == dict(tests_run=6, failures=0, errors=0, skipped=0)
        snapshot = archive.snapshot(D, native, recipe['native_pointer'])
        case = snapshot['attempt']/'native-gate/native/AxoneNativeProbe/ReopensRealJointCalDataAndRejectsCorruptColdCopies'
        summary = archive.read(case/'joint-calibration-summary.json')
        packet = archive.values(case/'primary-store', summary['journal'][0]['window_reference'])
        rows = []
        for envelope in packet[1:]:
            image = envelope['physical']['model_before']; nodes = image['model']['nodes']
            root, = [node for node in nodes if node['path'] == '$']
            parameter = root['parameters']['NumSomaMembraneParts']
            channels = len(envelope['native']['samples'][0]['soma'])
            assert channels == 2 and 'mask' in parameter and parameter['binding'] is False
            assert parameter['data'] == dict(type='signed_integer', value='2')
            assert durable.identity(image, channels) == image['sha256']
            rows.append(dict(receiver_id=envelope['receiver_id'], native_soma_channels=channels,
                actual_typed_property=parameter, physical_image_sha256=image['sha256'],
                all_property_metadata_still_hashed=True))
        save(OUT/'property-diagnosis.json', dict(complete=True, actual_saved_property_metadata=rows,
            old_identity_only_function_changed=True, old_reading_error_preserved=True,
            original_immutable_archive_verified=True, models_executed=False))
        sealer = original.load('store5_property430_archive_root', OLD/'archive_sealer.py')
        result = archive.read_closed_bundle(D, native, owner_ref=recipe['native_owner'], pointer_ref=recipe['native_pointer'],
            permanent_claim=recipe['permanent_claim'], witness_ref=recipe['observer_binding']['witness'], source_root=SDK,
            git_blob=lambda repo, commit, path: git(GIT, CACHE/repo, 'show', commit+':'+path),
            gitlink=lambda commit, path: git(GIT, CACHE, 'rev-parse', commit+':'+path).decode().strip(),
            verify_runtime=original.verify_runtime, source_closure=source_closure, root_identity=sealer.root_identity)
        save(OUT/'independent-reading.json', result)
        assert source_closure(SDK) == before
        assert bound(policy['original_reading']) == old_reading and bound(policy['original_proof']) == original_proof
        state.update(complete=result['engineering_gate_accepted'], engineering_gate_accepted=result['engineering_gate_accepted'],
            independent_reading_complete=result['independent_reading_complete'], original_native_checks_passed=result['original_native_checks_passed'],
            reading=dict(path=str(OUT/'independent-reading.json'), **record(OUT/'independent-reading.json')),
            base_sdk_unchanged=True, original423_negative_result_preserved=True, only_identity_function_changed=True,
            producer_root=own['root_commit'], original_recipe=policy['original_recipe_record'])
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(complete=False, models_executed=False, native_repeated=False, full_P8_accepted=False)
    try:
        limits = read(OWN/'protocol.json')['limits']
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                output=C/'store5-property430-job-01', **limits) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
