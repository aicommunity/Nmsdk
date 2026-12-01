"""Materialize published source blobs and check the foundation declaration on .15."""
from __future__ import annotations
import argparse
import ast
import base64
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import subprocess
import sys
import traceback

GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
BRANCH = 'work/axone_timelearner/18-foundation-integration'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/'


def command(repo, *args):
    result = subprocess.run([str(GIT), '-C', str(repo), *args], capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.decode('utf-8', errors='replace'))
    return result.stdout


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-commit', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); sys.dont_write_bytecode = True
    assert socket.gethostname().upper() == 'AQUA3060'
    assert len(args.root_commit) == 40 and all(c in '0123456789abcdef' for c in args.root_commit)
    output = args.output.resolve()
    assert output.is_relative_to(CONTROL) and not output.exists()
    output.mkdir()
    state = {'kind': 'axone_foundation_source_preparation', 'schema_version': 1, 'complete': False,
             'root_commit': args.root_commit, 'source_records': [], 'models_executed': False,
             'native_build_started': False, 'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        command(ROOT, 'fetch', '--no-recurse-submodules', 'origin', BRANCH)
        modules = {}
        for name in ('Bin', 'Libraries/Nmsdk-PulseLib', 'Rdk'):
            command(ROOT/name, 'fetch', '--no-recurse-submodules', 'origin', BRANCH)
            modules[name] = command(ROOT, 'ls-tree', args.root_commit, name).decode().split()[2]

        def materialize(name):
            target = output/name
            if target.exists():
                return
            repo, commit, relative = ROOT, args.root_commit, name
            for prefix, head in modules.items():
                if name.startswith(prefix+'/'):
                    repo, commit, relative = ROOT/prefix, head, name[len(prefix)+1:]
                    break
            raw = command(repo, 'show', commit+':'+relative)
            target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
            if target.suffix == '.py':
                ast.parse(raw, filename=name)
            state['source_records'].append({'workspace_path': name, 'raw_sha256': hashlib.sha256(raw).hexdigest()})

        generator = SCRIPTS+'generate_foundation_integration_contract.py'
        materialize(generator)
        for identifier in ('P2-P8-source-binding-integration-v7', 'P3-passive-transfer-v5'):
            materialize(BASE+identifier+'.json')
        module = load(output/generator, 'foundation_generator')
        for name in module.source_paths():
            materialize(name)
        result = subprocess.run([sys.executable, '-I', '-S', '-B', str(output/generator)], capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stdout+result.stderr)
        for path in sorted(output.rglob('*.ps1')):
            ps = "$t=$null;$e=$null;[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$t,[ref]$e)|Out-Null;if($e.Count){$e|Out-String|Write-Output;exit 1}"
            result = subprocess.run(['powershell.exe', '-NoProfile', '-EncodedCommand', base64.b64encode(ps.encode('utf-16le')).decode()], capture_output=True, text=True)
            if result.returncode:
                raise RuntimeError(result.stdout+result.stderr)
        declaration = output/module.DESTINATION; contract = json.loads(declaration.read_bytes())
        gate = load(output/SCRIPTS/'Run-Server15NativeGate.py', 'foundation_gate')
        assert len(gate.declared_tests(contract, '', 'all')) == 143
        scopes = load(output/SCRIPTS/'foundation_contract.py', 'foundation_scope_controls')
        mutations = []
        for name in ('changed_scope_metadata', 'missing_native_case', 'duplicate_source_record'):
            altered = copy.deepcopy(contract)
            if name == 'changed_scope_metadata':
                altered['scope_contracts']['source_binding']['contract']['guard_skipping'] = True
            elif name == 'missing_native_case':
                altered['expected_test_ids'].pop()
            else:
                altered['source_records'].append(copy.deepcopy(altered['source_records'][0]))
            try:
                scopes.scope_contract(altered, 'source_binding', output)
            except RuntimeError as error:
                mutations.append({'name': name, 'rejected': True, 'reason': str(error)})
            else:
                raise RuntimeError('foundation_false_contract_accepted')
        staged = []
        for source, name in (('Validate-Server15FoundationIntegration.ps1', 'Validate-Server15FoundationIntegration-v2.ps1'),
                             ('Seal-Server15Attempt.py', 'Seal-Server15Attempt-foundation-v2.py')):
            raw = (output/SCRIPTS/source).read_bytes(); path = CONTROL/name
            if path.exists():
                assert path.read_bytes() == raw
            else:
                path.write_bytes(raw)
            staged.append({'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest()})
        state.update(complete=True, declared_native_cases=143, scope_mutations=mutations, staged=staged,
                     protocol_sha256=hashlib.sha256(declaration.read_bytes()).hexdigest(), modules=modules)
    except Exception:
        state['failure'] = traceback.format_exc()
    (output/'preparation.json').write_text(json.dumps(state, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({key: state.get(key) for key in ('complete', 'declared_native_cases', 'protocol_sha256', 'failure', 'staged')}))
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
