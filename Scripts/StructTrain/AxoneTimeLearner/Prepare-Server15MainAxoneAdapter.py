"""Prepare source-only main adapter declarations; no C++ build or model."""
from __future__ import annotations
import argparse
import ast
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest
import zipfile

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH = 'work/axone_timelearner/22-main-axone-adapter'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'


def git(repo, *args):
    p = subprocess.run([GIT, '-C', str(repo), *args], capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode('utf-8', errors='replace'))
    return p.stdout


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-commit', required=True); parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(); sys.dont_write_bytecode = True
    assert socket.gethostname().upper() == 'AQUA3060'
    assert len(args.root_commit) == 40 and all(c in '0123456789abcdef' for c in args.root_commit)
    out = args.output.resolve(); assert out.is_relative_to(CONTROL) and not out.exists(); out.mkdir()
    source = out/'source'
    state = {'kind': 'axone_main_adapter_source_preparation', 'schema_version': 1, 'complete': False,
        'source_root_commit': args.root_commit, 'source_records': [], 'models_executed': False,
        'native_build_started': False, 'native_cpp_tests_run': False,
        'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git(ROOT, 'fetch', '--no-recurse-submodules', 'origin', BRANCH)
        state['source_root_tree'] = git(ROOT, 'rev-parse', args.root_commit+'^{tree}').decode().strip()
        modules = {}
        for prefix in ('Bin', 'Libraries/Nmsdk-PulseLib', 'Rdk'):
            git(ROOT/prefix, 'fetch', '--no-recurse-submodules', 'origin', BRANCH)
            modules[prefix] = git(ROOT, 'ls-tree', args.root_commit, prefix).decode().split()[2]
        state['source_modules'] = modules

        def materialize(name):
            path = source/name
            if path.exists():
                return
            repo, commit, relative = ROOT, args.root_commit, name
            for prefix, head in modules.items():
                if name.startswith(prefix+'/'):
                    repo, commit, relative = ROOT/prefix, head, name[len(prefix)+1:]; break
            payload = git(repo, 'show', commit+':'+relative)
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(payload)
            if path.suffix == '.py':
                ast.parse(payload, filename=name)
            state['source_records'].append({'workspace_path': name, 'bytes': len(payload),
                'sha256': hashlib.sha256(payload).hexdigest()})

        paths = git(ROOT, 'ls-tree', '-r', '--name-only', args.root_commit, 'Scripts/StructTrain/TimeLearner').decode().splitlines()
        python_paths = [name for name in paths if name.endswith('.py')]
        assert python_paths
        for name in python_paths:
            materialize(name)
        materialize(SCRIPTS+'generate_main_axone_training_source.py')
        materialize(BASE+'P4/main-matrix-inputs-v1/manifest.json')
        generator = load('main_training_source_generator', source/SCRIPTS/'generate_main_axone_training_source.py')
        for name in generator.source_paths(source):
            materialize(name)
        generated, replayed = out/'generated', out/'replayed'
        first = generator.generate(source, generated, Path(r'E:\Nmsdk-AxoneTimeLearner-Data'))
        second = generator.generate(source, replayed, Path(r'E:\Nmsdk-AxoneTimeLearner-Data'))
        inventory = lambda folder: {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                                    for p in folder.rglob('*') if p.is_file()}
        first_inventory, second_inventory = inventory(generated), inventory(replayed)
        assert first == second and first_inventory == second_inventory and len(first_inventory) == 263
        state['generation'] = first
        state['deterministic_replay'] = {'files_compared': len(first_inventory), 'byte_identical': True}
        gate = load('main_source_native_gate', source/SCRIPTS/'Run-Server15NativeGate.py')
        admission = json.loads((generated/generator.ADMISSION).read_bytes())
        training = json.loads((generated/generator.TRAINING).read_bytes())
        assert len(gate.declared_tests(admission, '', 'all')) == 9
        assert len(gate.declared_tests(training, '', 'all')) == 260

        def rejects(value):
            try:
                gate.require_executable_recipe({'runtime_execution_allowed': value})
            except RuntimeError as error:
                assert str(error) == 'source_declaration_is_not_executable'
            else:
                raise AssertionError('non_boolean_true_must_not_authorize_a_model')

        suite = unittest.TestSuite()
        for label, value in (('false', False), ('zero', 0), ('one', 1), ('null', None), ('string_true', 'true'), ('array', [])):
            def check(value=value):
                rejects(value)
            check.__name__ = 'reject_'+label
            suite.addTest(unittest.FunctionTestCase(check))
        def accepts_true():
            gate.require_executable_recipe(admission)
        def accepts_legacy_absent_field():
            gate.require_executable_recipe({})
        suite.addTest(unittest.FunctionTestCase(accepts_true)); suite.addTest(unittest.FunctionTestCase(accepts_legacy_absent_field))
        stream = io.StringIO(); result = unittest.TextTestRunner(stream=stream).run(suite)
        state['python_tests'] = {'testsRun': result.testsRun, 'skipped': len(result.skipped),
            'errors': len(result.errors), 'failures': len(result.failures), 'output': stream.getvalue()}
        assert result.testsRun == 8 and not result.skipped and result.wasSuccessful()
        rejects(training['runtime_execution_allowed'])
        package = out/'main-axone-adapter-source-v1.zip'
        with zipfile.ZipFile(package, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
            for name in sorted(first_inventory):
                archive.write(generated/name, name)
        state['source_package'] = {'path': str(package), 'bytes': package.stat().st_size,
            'sha256': hashlib.sha256(package.read_bytes()).hexdigest(), 'contains_raw_model_data': False}
        state.update(complete=True, python_package_files=len(python_paths))
    except Exception:
        state['failure'] = traceback.format_exc()
    (out/'preparation.json').write_text(json.dumps(state, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k: state.get(k) for k in ('complete', 'generation', 'deterministic_replay', 'python_tests', 'source_package', 'failure')}))
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
