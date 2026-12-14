"""Check resource/binding code against real closed metadata, without models."""
from __future__ import annotations
import argparse
import ast
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH = 'work/axone_timelearner/23-main-execution'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'


def git(repo, *args, payload=None):
    p = subprocess.run([GIT, '-C', str(repo), *args], input=payload, capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode('utf-8', errors='replace'))
    return p.stdout


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit', required=True); p.add_argument('--output', required=True, type=Path)
    p.add_argument('--test-output', required=True, type=Path); p.add_argument('--initialize-capacity', action='store_true')
    a = p.parse_args(); sys.dont_write_bytecode = True
    assert socket.gethostname().upper() == 'AQUA3060' and len(a.root_commit) == 40 and all(c in '0123456789abcdef' for c in a.root_commit)
    out = a.output.resolve(); tests = a.test_output.resolve()
    assert out.is_relative_to(CONTROL) and not out.exists() and tests.is_relative_to(DATA/'Experiments') and not tests.exists()
    out.mkdir(); tests.mkdir(parents=True)
    source = out/'source'; state = {'kind': 'axone_main_execution_source_preparation', 'schema_version': 1,
        'complete': False, 'source_root_commit': a.root_commit, 'source_records': [], 'models_executed': False,
        'native_build_started': False, 'native_process_tests_executed': False,
        'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git(ROOT, 'fetch', '--no-recurse-submodules', 'origin', BRANCH)
        state['source_root_tree'] = git(ROOT, 'rev-parse', a.root_commit+'^{tree}').decode().strip()
        modules = {}
        for prefix in ('Bin', 'Libraries/Nmsdk-PulseLib', 'Rdk'):
            git(ROOT/prefix, 'fetch', '--no-recurse-submodules', 'origin', BRANCH)
            modules[prefix] = git(ROOT, 'ls-tree', a.root_commit, prefix).decode().split()[2]
        state['source_modules'] = modules
        # Batch the newly declared Bin blobs, avoiding one network promisor
        # fetch for each separate git-show subprocess.
        selected = [BASE[4:]+n for n in ('P4/main-matrix-inputs-v1', 'P6/main-inputs-v1',
            'P4/main-axone-training-source-v1', 'P4/main-axone-training-index.json',
            'protocols/P4-main-axone-admission-v1.json', 'protocols/P4-main-axone-training-source-v1.json')]
        rows = git(ROOT/'Bin', 'ls-tree', '-r', modules['Bin'], '--', *selected).decode().splitlines()
        wants = sorted({row.split()[2] for row in rows})
        assert len(rows) == 1049 and len(wants) == 1049
        git(ROOT/'Bin', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-c', 'fetch.negotiationAlgorithm=noop',
            'fetch', '--quiet', '--no-tags', '--no-write-fetch-head', '--no-auto-maintenance',
            '--recurse-submodules=no', '--filter=blob:none', 'origin', '--stdin', payload=('\n'.join(wants)+'\n').encode('ascii'))

        def materialize(name):
            path = source/name
            if path.exists():
                return
            repo, commit, relative = ROOT, a.root_commit, name
            for prefix, head in modules.items():
                if name.startswith(prefix+'/'):
                    repo, commit, relative = ROOT/prefix, head, name[len(prefix)+1:]; break
            raw = git(repo, 'show', commit+':'+relative)
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
            if path.suffix == '.py':
                ast.parse(raw, filename=name)
            state['source_records'].append({'workspace_path': name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})

        protocol = BASE+'protocols/P4-main-axone-training-source-v1.json'; materialize(protocol)
        for item in json.loads((source/protocol).read_bytes())['source_records']:
            materialize(item['workspace_path'])
        for name in ('main_execution_budget.py', 'main_capacity.py', 'bind_main_axone_training.py',
                     'run_main_axone_canonical_case.py', 'test_main_execution.py', 'Prepare-Server15MainExecution.py'):
            materialize(SCRIPTS+name)
        sys.path.insert(0, str(source)); sys.path.insert(0, str(source/SCRIPTS))
        os.environ['PATH'] = str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH', '')
        os.environ['AXONE_MAIN_EXECUTION_TEST_ROOT'] = str(tests)
        module = load('test_main_execution', source/SCRIPTS/'test_main_execution.py')
        suite = unittest.defaultTestLoader.loadTestsFromModule(module)
        binder = load('binding_source_probe', source/SCRIPTS/'bind_main_axone_training.py')
        seal = load('execution_source_archive_reader', source/SCRIPTS/'Seal-Server15Attempt.py')
        data, marker, _ = seal.root_identity(DATA, binder.ARCHIVE)
        wrong = data/'Seals/common-conditions-full-89d084b1-01/pointer.archive.json'

        def rejects_wrong_real_native_admission():
            try:
                binder.declaration_admission(source, ROOT, a.root_commit, data, wrong, seal)
            except ValueError as error:
                assert str(error) == 'main_binding_wrong_declaration_admission'
            else:
                raise AssertionError('a real passed fourteen-case gate is not the nine-case declaration admission')

        def binding_refusal_leaves_no_runnable_index():
            destination = out/'not-authorized-output'
            try:
                binder.bind(source, ROOT, a.root_commit, data, wrong, CONTROL/'main-capacity-v1', destination)
            except ValueError as error:
                assert str(error) == 'main_binding_wrong_declaration_admission'
            else:
                raise AssertionError('binding unexpectedly succeeded')
            assert not destination.exists()

        suite.addTest(unittest.FunctionTestCase(rejects_wrong_real_native_admission))
        suite.addTest(unittest.FunctionTestCase(binding_refusal_leaves_no_runnable_index))
        stream = io.StringIO(); result = unittest.TextTestRunner(stream=stream).run(suite)
        state['python_tests'] = {'testsRun': result.testsRun, 'skipped': len(result.skipped),
            'errors': len(result.errors), 'failures': len(result.failures), 'output': stream.getvalue()}
        assert result.testsRun == 18 and not result.skipped and result.wasSuccessful(), stream.getvalue()
        state['verified_cost_basis'] = binder.cost_basis(seal, data)
        if a.initialize_capacity:
            pool_type = load('execution_source_capacity', source/SCRIPTS/'main_capacity.py').DiskCapacity
            directory = CONTROL/'main-capacity-v1'
            pool = pool_type(directory) if directory.exists() else pool_type.create(directory, data, binder.ARCHIVE, marker['volume_serial'], 1500000000000)
            assert (pool.capability['storage_id'] == binder.ARCHIVE and pool.capability['volume_serial'] == marker['volume_serial'] and
                    pool.capability['capacity_bytes'] == 1500000000000)
            with pool.transaction() as db:
                state['capacity_registry'] = {'directory': str(directory), 'capability': pool.capability, 'quantities': pool.quantities(db)}
        state['complete'] = True
    except Exception:
        state['failure'] = traceback.format_exc()
    (out/'preparation.json').write_text(json.dumps(state, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k: state.get(k) for k in ('complete', 'python_tests', 'verified_cost_basis', 'capacity_registry', 'failure')}))
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
