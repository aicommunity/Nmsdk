"""Materialize the published policy scope and run six data-only Python checks."""
from __future__ import annotations
import argparse
import ast
import base64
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

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH = 'work/axone_timelearner/20-dendritic-policy'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'


def command(repo, *args):
    p = subprocess.run([GIT, '-C', str(repo), *args], capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode('utf-8', errors='replace'))
    return p.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-commit', required=True); parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); sys.dont_write_bytecode = True
    assert socket.gethostname().upper() == 'AQUA3060'
    assert len(args.root_commit) == 40 and all(c in '0123456789abcdef' for c in args.root_commit)
    out = args.output.resolve(); assert out.is_relative_to(CONTROL) and not out.exists(); out.mkdir()
    state = {'kind': 'axone_dendritic_policy_source_preparation', 'schema_version': 1, 'complete': False,
        'root_commit': args.root_commit, 'source_records': [], 'models_executed': False, 'native_build_started': False,
        'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        command(ROOT, 'fetch', '--no-recurse-submodules', 'origin', BRANCH); modules = {}
        for prefix in ('Bin', 'Libraries/Nmsdk-PulseLib', 'Rdk'):
            command(ROOT/prefix, 'fetch', '--no-recurse-submodules', 'origin', BRANCH)
            modules[prefix] = command(ROOT, 'ls-tree', args.root_commit, prefix).decode().split()[2]

        def materialize(name):
            path = out/name
            if path.exists():
                return
            repo, head, relative = ROOT, args.root_commit, name
            for prefix, commit in modules.items():
                if name.startswith(prefix+'/'):
                    repo, head, relative = ROOT/prefix, commit, name[len(prefix)+1:]; break
            raw = command(repo, 'show', head+':'+relative); path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
            if path.suffix == '.py':
                ast.parse(raw, filename=name)
            state['source_records'].append({'workspace_path': name, 'raw_sha256': hashlib.sha256(raw).hexdigest()})

        # Materialize the full published Python package before rglob constructs
        # its declaration; the partial tools tree must not silently omit imports.
        paths = command(ROOT, 'ls-tree', '-r', '--name-only', args.root_commit,
                        'Scripts/StructTrain/TimeLearner').decode().splitlines()
        python_paths = [name for name in paths if name.endswith('.py')]
        assert python_paths
        for name in python_paths:
            materialize(name)
        generator = SCRIPTS+'generate_dendritic_policy_contract.py'; materialize(generator)
        spec = importlib.util.spec_from_file_location('policy_generator', out/generator)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        for name in module.source_paths():
            materialize(name)
        p = subprocess.run([sys.executable, '-I', '-S', '-B', str(out/generator)], capture_output=True, text=True)
        if p.returncode:
            raise RuntimeError(p.stdout+p.stderr)
        for path in sorted(out.rglob('*.ps1')):
            ps = "$t=$null;$e=$null;[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$t,[ref]$e)|Out-Null;if($e.Count){$e|Out-String|Write-Output;exit 1}"
            p = subprocess.run(['powershell.exe', '-NoProfile', '-EncodedCommand', base64.b64encode(ps.encode('utf-16le')).decode()], capture_output=True, text=True)
            if p.returncode:
                raise RuntimeError(p.stdout+p.stderr)
        sys.path.insert(0, str(out))
        suite = unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_candidate_window_declared_envelope')
        stream = io.StringIO(); result = unittest.TextTestRunner(stream=stream).run(suite)
        state['python_tests'] = {'testsRun': result.testsRun, 'skipped': len(result.skipped),
            'errors': len(result.errors), 'failures': len(result.failures), 'output': stream.getvalue()}
        assert result.testsRun == 6 and not result.skipped and result.wasSuccessful()
        declaration = out/module.DESTINATION; contract = json.loads(declaration.read_bytes())
        spec = importlib.util.spec_from_file_location('policy_native_gate', out/SCRIPTS/'Run-Server15NativeGate.py')
        gate = importlib.util.module_from_spec(spec); spec.loader.exec_module(gate)
        assert len(gate.declared_tests(contract, '', 'all')) == 223
        staged = []
        for source, name in (('Validate-Server15DendriticPolicy.ps1', 'Validate-Server15DendriticPolicy-v1.ps1'),
                             ('Seal-Server15Attempt.py', 'Seal-Server15Attempt-dendritic-policy-v1.py')):
            raw = (out/SCRIPTS/source).read_bytes(); path = CONTROL/name
            if path.exists():
                assert path.read_bytes() == raw
            else:
                path.write_bytes(raw)
            staged.append({'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest()})
        state.update(complete=True, modules=modules, declared_native_cases=223, staged=staged,
            protocol_sha256=hashlib.sha256(declaration.read_bytes()).hexdigest(), python_package_files=len(python_paths))
    except Exception:
        state['failure'] = traceback.format_exc()
    (out/'preparation.json').write_text(json.dumps(state, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({key: state.get(key) for key in ('complete', 'declared_native_cases', 'protocol_sha256', 'python_tests', 'failure', 'staged')}))
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
