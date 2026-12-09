"""Qualify and author all 400 post-Cal evaluation declarations, no models."""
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
OWN = C/'p8-evaluation428-source-01'
OWNER = C/'p8-evaluation428-owner-01'
OUT = D/'Reviews/p8-evaluation428-qualification-01'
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


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']; assert record(path) == {k: package[k] for k in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    assert Path(__file__).read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+own['workspace_path'])
    for row in own['files']:
        path = OWN/row['name']; assert record(path) == {k: row[k] for k in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
        if path.suffix == '.py': ast.parse(path.read_bytes(), filename=str(path))
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_P8_independent_evaluation_source_qualification' and policy['schema_version'] == 1
    assert policy['expected_tests'] == 14 and policy['expected_panels'] == 400
    assert policy['models_allowed'] is False and policy['compiler_allowed'] is False
    assert policy['runtime_execution_allowed'] is False
    assert policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=1800)
    assert (OWN/'p8_common_input_panels.py').read_bytes() == git(GIT, CACHE, 'show',
        '1984573c8f8e7b2ffb9c4635a46f622f2c2c0b75:Scripts/StructTrain/AxoneTimeLearner/p8_common_input_panels.py')
    return own, policy


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, models_executed=False, compiler_executed=False,
                 native_repeated=False, full_P8_accepted=False, source_tests_repeated=False)
    try:
        before = source_closure(SDK); own, policy = declaration()
        panels = load('p8_common_input_panels', OWN/'p8_common_input_panels.py')
        evaluation = load('p8_independent_evaluation', OWN/'p8_independent_evaluation.py')
        materialized = OUT/'inputs'; (materialized/'Bin').mkdir(parents=True)
        panel_index = git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+panels.PANEL_BASE+'index.json')
        assert panels.raw_record(panel_index) == policy['published_panel_index_record']
        import json
        index = json.loads(panel_index)
        expected = [panels.corpus_path(s) for s in panels.SPANS]+[row['workspace_path'] for row in index['panels']]
        assert len(expected) == len(set(expected)) == 405
        inventory = {}
        for path in [*expected, panels.PANEL_BASE+'index.json']:
            assert path.startswith(('Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-inputs-v1/', panels.PANEL_BASE))
            assert '..' not in Path(path).parts
            raw = git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+path)
            assert 0 < len(raw) <= 1024**2
            dest = materialized/'Bin'/path; dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as stream: stream.write(raw)
            inventory[path] = panels.raw_record(raw)
        assert sum(row['bytes'] for row in inventory.values()) <= 16*1024**2
        os.environ['AXONE_READER_SOURCE_ROOT'] = str(materialized)
        tests = load('test_p8_independent_evaluation', OWN/'test_p8_independent_evaluation.py')
        with (OUT/'source-tests.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
                unittest.defaultTestLoader.loadTestsFromTestCase(tests.IndependentEvaluationTests))
        state['source_tests'] = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        assert state['source_tests'] == dict(tests_run=14, failures=0, errors=0, skipped=0)
        loader = lambda path: (materialized/'Bin'/path).read_bytes()
        values = evaluation.configuration_set(loader)
        assert len(values) == 400 and values == evaluation.configuration_set(loader)
        records = []; total = 0
        for path, raw in sorted(values.items()):
            assert path.startswith(evaluation.BASE) and len(raw) <= 1024**2
            total += len(raw); assert total <= 256*1024**2
            dest = OUT/'generated'/path; dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as stream: stream.write(raw)
            value = json.loads(raw)
            records.append(dict(workspace_path=path, id=value['id'], **record(dest)))
        result_index = dict(kind='axone_p8_independent_evaluation_source_index', schema_version=1,
            runtime_execution_allowed=False, generator_source_root=own['root_commit'],
            input_bin_commit=own['bin_commit'], panel_count=400, declarations=records,
            experiments_performed=0, full_P8_accepted=False, native_executor_and_real_frozen_model_still_required=True)
        path = OUT/'generated'/(evaluation.BASE+'index.json'); save(path, result_index)
        save(OUT/'input-inventory.json', inventory)
        assert source_closure(SDK) == before
        state.update(complete=True, producer_root=own['root_commit'], input_bin_commit=own['bin_commit'],
            declaration_count=400, declaration_bytes=total, all_400_scientific_input_panels_preserved=True,
            independent_Test_and_historical_and_cold_roles_separate=True,
            exact_primary_1_plus_256_projection_per_receiver=True,
            generated_index=dict(path=str(path), **record(path)),
            input_inventory=dict(path=str(OUT/'input-inventory.json'), **record(OUT/'input-inventory.json')),
            source_records={row['name']: {k: row[k] for k in ('bytes', 'sha256')} for row in own['files']},
            reproducible_exact_bytes=True, base_sdk_unchanged=True, old_source_suites_repeated=False,
            actual_scientific_Test_performed=False, native_evaluation_executor_still_required=True)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; OWNER.mkdir(exist_ok=False)
    state = dict(complete=False, models_executed=False, full_P8_accepted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'p8-evaluation428-job-01', memory_bytes=2*1024**3,
                         maximum_processes=16, maximum_wall_seconds=1800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
