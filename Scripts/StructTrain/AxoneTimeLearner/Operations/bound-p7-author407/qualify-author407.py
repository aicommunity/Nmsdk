"""Qualify the new authoring controller and actual source graph on .15."""
import ast
import importlib.util
import os
from pathlib import Path
import socket
import sys
import traceback
import unittest

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'author407-qualification-source-01'
OWNER = C/'author407-qualification-owner-01'
OUT = D/'Reviews/author407-qualification-01'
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


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, models_executed=False,
                 scientific_P7_admitted=False, actual_authoring_controller_registered=False)
    try:
        own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
        controller = load('qualified_author407_controller', OWN/'author-bound-p7407.py')
        controller.import_packs(own, OWN)
        for row in own['files']:
            path = OWN/row['name']
            assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
            assert path.read_bytes() == git(controller.GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
            if path.suffix == '.py': ast.parse(path.read_bytes(), filename=str(path))
        assert record(OWN/'protocol.json') == own['policy_record']
        assert (OWN/'protocol.json').read_bytes() == git(controller.GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
        policy = read(OWN/'protocol.json')
        assert policy['kind'] == 'axone_P7_authoring_controller_qualification' and policy['schema_version'] == 1
        assert policy['expected_tests'] == 11 and not policy['compiler_allowed'] and not policy['models_allowed']
        assert policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=900)
        before = source_closure(SDK)
        source = OUT/'source'; inventory = controller.snapshot(own, source)
        save(OUT/'source-files.json', inventory, maximum=32*1024**2)
        controller.pin_source(source)
        policy = dict(policy, authoring_root_commit=own['root_commit'], authoring_bin_commit=own['bin_commit'])
        bridge = controller.cpp_bridge(source, policy)
        save(OUT/'cpp-source-bridge.json', bridge)
        tests = load('author407_new_orchestration_tests', OWN/'test_p7_authoring_pipeline.py')
        suite = unittest.defaultTestLoader.loadTestsFromModule(tests)
        with (OUT/'tests.stderr.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        counts = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        state['source_tests'] = counts
        assert counts == dict(tests_run=11, failures=0, errors=0, skipped=0)
        controller.snapshot_unchanged(source, inventory)
        assert source_closure(SDK) == before
        state.update(complete=True, producer_root=own['root_commit'], actual_cpp_bridge_files=9,
            actual_source_snapshot_materialized=True, root_source_files=len(inventory['root']),
            bin_source_files=len(inventory['Bin']), snapshot_bytes=sum(row['bytes'] for family in inventory.values() for row in family.values()),
            cpp_bridge=dict(path=str(OUT/'cpp-source-bridge.json'), **record(OUT/'cpp-source-bridge.json')),
            source_inventory=dict(path=str(OUT/'source-files.json'), **record(OUT/'source-files.json')),
            compiled_sdk_unchanged=True, actual310_configs_generated=False, old_source_suites_repeated=False,
            source_fixtures_are_model_results=False)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'author407-qualification-job-01', memory_bytes=2*1024**3,
                         maximum_processes=16, maximum_wall_seconds=900) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
