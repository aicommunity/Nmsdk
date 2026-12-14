"""Check the composed P5/P6 sources without compiling or executing a model."""
from __future__ import annotations
import argparse
import ast
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import subprocess
import sys
import traceback

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH = 'work/axone_timelearner/19-local-m4-foundation'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/'


def command(repo, *args):
    p = subprocess.run([GIT, '-C', str(repo), *args], capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode('utf-8', errors='replace'))
    return p.stdout


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-commit', required=True); parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); sys.dont_write_bytecode = True
    assert socket.gethostname().upper() == 'AQUA3060'
    assert len(args.root_commit) == 40 and all(c in '0123456789abcdef' for c in args.root_commit)
    out = args.output.resolve(); assert out.is_relative_to(CONTROL) and not out.exists(); out.mkdir()
    state = {'kind': 'axone_local_m4_foundation_source_preparation', 'schema_version': 1, 'complete': False,
             'root_commit': args.root_commit, 'models_executed': False, 'native_build_started': False, 'source_records': [],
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

        for filename in ('P5-local-m4-training-v1.json', 'P6-local-m4-evaluation-source-v1.json'):
            materialize(BASE+filename)
            for record in json.loads((out/BASE/filename).read_bytes())['source_records']:
                materialize(record['workspace_path'])
        generators = []
        for name, arguments in (('generate_local_m4_contract.py', []), ('generate_local_m4_evaluation_contract.py', ['--source-only'])):
            materialize(SCRIPTS+name); module = load(out/SCRIPTS/name, name.replace('.', '_'))
            for path in module.source_paths() if not arguments else module.source_paths(False):
                materialize(path)
            generators.append((name, arguments))
        for name, arguments in generators:
            p = subprocess.run([sys.executable, '-I', '-S', '-B', str(out/SCRIPTS/name), *arguments], capture_output=True, text=True)
            if p.returncode:
                raise RuntimeError(p.stdout+p.stderr)
        for path in sorted(out.rglob('*.ps1')):
            ps = "$t=$null;$e=$null;[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$t,[ref]$e)|Out-Null;if($e.Count){$e|Out-String|Write-Output;exit 1}"
            p = subprocess.run(['powershell.exe', '-NoProfile', '-EncodedCommand', base64.b64encode(ps.encode('utf-16le')).decode()], capture_output=True, text=True)
            if p.returncode:
                raise RuntimeError(p.stdout+p.stderr)
        gate = load(out/SCRIPTS/'Run-Server15NativeGate.py', 'local_m4_foundation_gate')
        training = json.loads((out/BASE/'P5-local-m4-training-v4.json').read_bytes())
        evaluation = json.loads((out/BASE/'P6-local-m4-evaluation-source-v4.json').read_bytes())
        assert len(gate.declared_tests(training, '', 'all')) == 12 and evaluation['model_execution_allowed'] is False
        try:
            gate.declared_tests(evaluation, '', 'all')
        except RuntimeError as error:
            rejected = str(error)
        else:
            raise RuntimeError('unbound_evaluation_declaration_was_executable')
        cpp = (out/'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp').read_text(encoding='utf-8')
        for token in ('class AxoneLocalM4Study:', 'class AxoneLocalM4Evaluation:',
                      'INSTANTIATE_TEST_SUITE_P(P5LocalM4,', 'INSTANTIATE_TEST_SUITE_P(P6LocalM4,'):
            assert cpp.count(token) == 1
        staged = []
        for source, target in (('Validate-Server15LocalM4Study.ps1', 'Validate-Server15LocalM4Study-foundation-v3.ps1'),
                               ('Seal-Server15Attempt.py', 'Seal-Server15Attempt-local-m4-foundation-v3.py'),
                               ('Validate-Server15LocalM4Evaluation.ps1', 'Validate-Server15LocalM4Evaluation-v4.ps1'),
                               ('Seal-Server15Attempt.py', 'Seal-Server15Attempt-local-m4-evaluation-v4.py')):
            raw = (out/SCRIPTS/source).read_bytes(); path = CONTROL/target
            if path.exists():
                assert path.read_bytes() == raw
            else:
                path.write_bytes(raw)
            staged.append({'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest()})
        protocols = {name: hashlib.sha256((out/BASE/name).read_bytes()).hexdigest()
                     for name in ('P5-local-m4-training-v4.json', 'P6-local-m4-evaluation-source-v4.json')}
        state.update(complete=True, modules=modules, protocols=protocols, staged=staged,
                     declared_training_cases=12, evaluation_without_training_rejected=rejected)
    except Exception:
        state['failure'] = traceback.format_exc()
    (out/'preparation.json').write_text(json.dumps(state, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({key: state.get(key) for key in ('complete', 'declared_training_cases', 'protocols', 'failure', 'staged')}))
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
