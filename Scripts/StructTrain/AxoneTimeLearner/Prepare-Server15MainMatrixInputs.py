"""Materialize committed sources, declare/replay/audit inputs; no native work."""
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
import zipfile

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH = 'work/axone_timelearner/21-main-matrix-inputs'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'


def git(repo, *args):
    p = subprocess.run([GIT, '-C', str(repo), *args], capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode('utf-8', errors='replace'))
    return p.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-commit', required=True); parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(); sys.dont_write_bytecode = True
    assert socket.gethostname().upper() == 'AQUA3060'
    assert len(args.root_commit) == 40 and all(c in '0123456789abcdef' for c in args.root_commit)
    out = args.output.resolve(); assert out.is_relative_to(CONTROL) and not out.exists(); out.mkdir()
    source = out/'source'
    state = {'kind': 'axone_main_matrix_input_preparation', 'schema_version': 1, 'complete': False,
        'source_root_commit': args.root_commit, 'source_records': [], 'models_executed': False,
        'native_build_started': False, 'native_tests_run': False,
        'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git(ROOT, 'fetch', '--no-recurse-submodules', 'origin', BRANCH)
        state['source_root_tree'] = git(ROOT, 'rev-parse', args.root_commit+'^{tree}').decode().strip()
        modules = {}
        for prefix in ('Bin', 'Libraries/Nmsdk-PulseLib', 'Rdk'):
            git(ROOT/prefix, 'fetch', '--no-recurse-submodules', 'origin', BRANCH)
            modules[prefix] = git(ROOT, 'ls-tree', args.root_commit, prefix).decode().split()[2]
        state['source_modules'] = modules
        names = [SCRIPTS+name for name in ('generate_main_matrix_inputs.py', 'audit_main_matrix_inputs.py',
            'test_main_matrix_inputs.py', 'generate_common_input_corpus.py', 'Prepare-Server15MainMatrixInputs.py')]
        names += ['Docs/StructTrain/AxoneTimeLearner/PassiveTransferMeasuredMap-20261130.json']
        names += [BASE+f'P6/common-inputs-v1/span{span}_f20000.json' for span in (25, 50, 100, 200, 480)]
        names += [BASE+'P5/local-m4-v1/corpus.json']
        for name in names:
            repo, commit, relative = ROOT, args.root_commit, name
            if name.startswith('Bin/'):
                repo, commit, relative = ROOT/'Bin', modules['Bin'], name[4:]
            payload = git(repo, 'show', commit+':'+relative)
            path = source/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(payload)
            if path.suffix == '.py':
                ast.parse(payload, filename=name)
            state['source_records'].append({'workspace_path': name, 'bytes': len(payload),
                'sha256': hashlib.sha256(payload).hexdigest()})
        generated, replay = out/'generated', out/'replayed'
        for destination in (generated, replay):
            p = subprocess.run([sys.executable, '-I', '-S', '-B', str(source/SCRIPTS/'generate_main_matrix_inputs.py'),
                '--source-root', str(source), '--output-root', str(destination)], capture_output=True, text=True)
            if p.returncode:
                raise RuntimeError(p.stdout+p.stderr)
        inventory = lambda folder: {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                                    for p in folder.rglob('*') if p.is_file()}
        first, second = inventory(generated), inventory(replay)
        assert first == second and len(first) == 786
        state['deterministic_replay'] = {'files_compared': len(first), 'byte_identical': True}
        p = subprocess.run([sys.executable, '-I', '-S', '-B', str(source/SCRIPTS/'audit_main_matrix_inputs.py'),
            '--input-root', str(generated), '--source-root', str(source), '--output', str(out/'audit.json')],
            capture_output=True, text=True)
        if p.returncode:
            raise RuntimeError(p.stdout+p.stderr)
        state['audit'] = json.loads((out/'audit.json').read_bytes())
        sys.path.insert(0, str(source/SCRIPTS))
        os.environ['AXONE_MAIN_INPUT_ROOT'] = str(generated)
        os.environ['AXONE_MAIN_SOURCE_ROOT'] = str(source)
        spec = importlib.util.spec_from_file_location('test_main_matrix_inputs', source/SCRIPTS/'test_main_matrix_inputs.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        suite = unittest.defaultTestLoader.loadTestsFromModule(module)
        stream = io.StringIO(); result = unittest.TextTestRunner(stream=stream).run(suite)
        state['python_tests'] = {'testsRun': result.testsRun, 'skipped': len(result.skipped),
            'errors': len(result.errors), 'failures': len(result.failures), 'output': stream.getvalue()}
        assert result.testsRun == 9 and not result.skipped and result.wasSuccessful(), stream.getvalue()
        package = out/'main-matrix-source-inputs-v1.zip'
        with zipfile.ZipFile(package, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
            for name in sorted(first):
                archive.write(generated/name, name)
        state['source_package'] = {'path': str(package), 'bytes': package.stat().st_size,
            'sha256': hashlib.sha256(package.read_bytes()).hexdigest(), 'contains_raw_model_data': False}
        state['complete'] = True
    except Exception:
        state['failure'] = traceback.format_exc()
    (out/'preparation.json').write_text(json.dumps(state, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k: state.get(k) for k in ('complete', 'deterministic_replay', 'python_tests', 'source_package', 'failure')}))
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
