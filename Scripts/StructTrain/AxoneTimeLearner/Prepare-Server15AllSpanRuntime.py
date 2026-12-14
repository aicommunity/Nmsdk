"""Check or bind the five-duration P5 runtime from exact Git objects on .15."""
from __future__ import annotations
import argparse
import ast
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace
import zipfile

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH = 'work/axone_timelearner/39-local-feedback-observer'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def git(repo, *args, payload=None):
    env = dict(os.environ, GIT_CONFIG_COUNT='2', GIT_CONFIG_KEY_0='gc.auto', GIT_CONFIG_VALUE_0='0',
               GIT_CONFIG_KEY_1='maintenance.auto', GIT_CONFIG_VALUE_1='false')
    p = subprocess.run([GIT, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repo), *args],
                       input=payload, capture_output=True, env=env)
    need(p.returncode == 0, p.stderr.decode('utf-8', errors='replace')[-3000:])
    return p.stdout


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit', required=True); p.add_argument('--output', type=Path, required=True)
    p.add_argument('--source-only', action='store_true')
    p.add_argument('--source-branch', default=BRANCH)
    p.add_argument('--capacity-directory', type=Path, default=CONTROL/'main-capacity-v1')
    p.add_argument('--cold-native-pointer', type=Path, default=DATA/'Seals/cold-feedback-full-076e0260-01/pointer.archive.json')
    p.add_argument('--cold-analysis-pointer', type=Path, default=DATA/'Seals/cold-feedback-full-076e0260-01-analysis-01/pointer.archive.json')
    a = p.parse_args(); sys.dont_write_bytecode = True
    need(socket.gethostname().upper() == 'AQUA3060' and re.fullmatch('[0-9a-f]{40}', a.root_commit), 'server15_and_exact_commit_required')
    need(re.fullmatch(r'work/axone_timelearner/[a-z0-9-]+', a.source_branch), 'declared_axone_source_branch_required')
    os.environ['PATH'] = str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH', '')
    out = a.output.resolve(); need(out.is_relative_to(CONTROL) and not out.exists(), 'fresh_source_preparation_required')
    out.mkdir()
    state = {'kind': 'axone_all_spans_local_m4_runtime_preparation', 'schema_version': 1, 'complete': False,
        'runtime_binding_complete': False, 'source_only': a.source_only, 'root_commit': a.root_commit, 'source_branch': a.source_branch,
        'models_executed': False, 'native_build_started': False, 'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        need(Path(git(ROOT, 'rev-parse', '--show-toplevel').decode().strip()).resolve() == ROOT.resolve(), 'root_git_alias')
        git(ROOT, 'fetch', '--quiet', '--no-recurse-submodules', 'origin', a.source_branch)
        git(ROOT, 'merge-base', '--is-ancestor', a.root_commit, 'origin/'+a.source_branch)
        modules = {}
        for prefix in ('Bin', 'Libraries/Nmsdk-PulseLib', 'Rdk'):
            need(Path(git(ROOT/prefix, 'rev-parse', '--show-toplevel').decode().strip()).resolve() == (ROOT/prefix).resolve(), 'module_git_alias')
            git(ROOT/prefix, 'fetch', '--quiet', '--no-recurse-submodules', 'origin', a.source_branch)
            modules[prefix] = git(ROOT, 'ls-tree', a.root_commit, prefix).decode().split()[2]
        source = out/'source'; source.mkdir()

        def location(name):
            for prefix, head in modules.items():
                if name.startswith(prefix+'/'):
                    return ROOT/prefix, head, name[len(prefix)+1:]
            return ROOT, a.root_commit, name

        def bootstrap(name):
            repo, head, relative = location(name)
            path = source/name; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(git(repo, 'show', head+':'+relative))

        for name in (SCRIPTS+'generate_all_span_local_m4_runtime.py', BASE+'/protocols/P5-local-m4-training-v7.json',
                     BASE+'/P5/all-spans-local-m4-source-v1/manifest.json'):
            bootstrap(name)
        gen = load(source/SCRIPTS/'generate_all_span_local_m4_runtime.py', 'p5_all_spans_runtime_producer')
        names = gen.sources(source); groups = {}
        for name in names:
            repo, head, relative = location(name)
            groups.setdefault((repo, head), []).append((name, relative))
        records = []; parsed = {'python': 0, 'powershell': 0}
        for (repo, head), rows in groups.items():
            tree = git(repo, 'ls-tree', '-r', '-z', head)
            blobs = {entry.split(b'\t', 1)[1].decode(): entry.split(b'\t', 1)[0].split()[2].decode()
                     for entry in tree.split(b'\0') if entry and b' blob ' in entry.split(b'\t', 1)[0]}
            wants = sorted({blobs[relative] for _, relative in rows})
            git(repo, '-c', 'fetch.negotiationAlgorithm=noop', 'fetch', '--quiet', '--no-tags', '--no-write-fetch-head',
                '--no-auto-maintenance', '--recurse-submodules=no', '--filter=blob:none', 'origin', '--stdin',
                payload=('\n'.join(wants)+'\n').encode())
            raw = git(repo, 'cat-file', '--batch', payload=''.join(head+':'+relative+'\n' for _, relative in rows).encode())
            offset = 0
            for name, _ in rows:
                end = raw.index(b'\n', offset); header = raw[offset:end].split()
                need(len(header) == 3 and header[1] == b'blob', 'source_blob_missing')
                size = int(header[2]); content = raw[end+1:end+1+size]; offset = end+size+2
                need(len(content) == size and raw[offset-1:offset] == b'\n', 'source_blob_truncated')
                if name.endswith('.py'):
                    ast.parse(content, filename=name); parsed['python'] += 1
                path = source/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(content)
                if name.endswith('.ps1'):
                    text = "$t=$null;$e=$null;[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$t,[ref]$e)|Out-Null;if($e.Count){$e|Out-String|Write-Output;exit 1}"
                    code = base64.b64encode(text.encode('utf-16le')).decode()
                    child = subprocess.run(['powershell.exe', '-NoProfile', '-EncodedCommand', code], capture_output=True, text=True)
                    need(child.returncode == 0, child.stdout+child.stderr); parsed['powershell'] += 1
                records.append({'workspace_path': name, 'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()})
            need(offset == len(raw), 'source_batch_trailing_bytes')
        declaration = load(source/SCRIPTS/'generate_all_span_local_m4_source.py', 'p5_all_spans_declaration_replay')
        replay = declaration.generate(source, out/'source-declaration-replay')
        need(len(replay) == 51 and all(raw == (source/name).read_bytes() for name, raw in replay.items()), 'source_fifty_not_reproduced_bytewise')
        checks = [{'id': 'replay_all_fifty_source_configurations', 'passed': True}]
        arguments = SimpleNamespace(source_root=source, output_root=out/'rejected-wrong-parent', git_root=ROOT,
            data_root=DATA, archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154', root_commit=a.root_commit,
            cold_native_pointer=DATA/'Seals/common-conditions-full-89d084b1-01/pointer.archive.json',
            cold_analysis_pointer=a.cold_analysis_pointer,
            archive_adapter=source/SCRIPTS/'Seal-Server15Attempt.py', gate_helper=source/SCRIPTS/'Analyze-Server15NativeProbeCost.py',
            archive_adapter_sha256=gen.record(source/SCRIPTS/'Seal-Server15Attempt.py')['sha256'],
            gate_helper_sha256=gen.record(source/SCRIPTS/'Analyze-Server15NativeProbeCost.py')['sha256'], capacity_directory=a.capacity_directory)
        try:
            gen.generate(arguments)
        except RuntimeError as error:
            need(str(error) == 'complete_cost_or_reference_inventory_required', 'wrong_parent_rejected_for_unexpected_reason:'+str(error))
        else:
            raise RuntimeError('incompatible_real_native_parent_was_accepted')
        need(not arguments.output_root.exists(), 'wrong_parent_created_runnable_files')
        checks.append({'id': 'reject_real_closed_fourteen_case_parent_for_cold_eleven', 'passed': True})
        state.update(source_modules=modules, parsed_sources=parsed, source_records=records,
            metadata_checks=checks, tests_run=len(checks), skipped=0, errors=0, runtime_execution_verified=False)
        if not a.source_only:
            arguments.cold_native_pointer = a.cold_native_pointer; arguments.output_root = out/'generated'
            first = gen.generate(arguments)
            arguments.output_root = out/'runtime-replay'; second = gen.generate(arguments)
            need(first == second and len(first) == 57, 'runtime_binding_not_reproduced_bytewise')
            gate = load(source/SCRIPTS/'Run-Server15NativeGate.py', 'p5_all_spans_declared_gate')
            protocols = []
            for name, raw in first.items():
                if name.startswith(BASE+'/protocols/'):
                    value = json.loads(raw); count = 50 if value['kind'] == 'axone_all_spans_local_m4_initialization_contract' else 11
                    need(len(gate.declared_tests(value, '', 'all')) == count, 'p5_runtime_declaration_not_accepted')
                    protocols.append({'protocol_id': value['protocol_id'], 'cases': count, 'bytes': len(raw),
                                      'sha256': hashlib.sha256(raw).hexdigest()})
            need(len(protocols) == 6, 'p5_all_six_runtime_protocols_required')
            bundle = out/'all-spans-local-m4-runtime-v1.zip'
            with zipfile.ZipFile(bundle, 'x', zipfile.ZIP_DEFLATED) as z:
                for name in sorted(first):
                    z.write(out/'generated'/name, name)
            checks.append({'id': 'bind_and_replay_fifty_configs_six_protocols_from_real_cold_evidence', 'passed': True})
            state.update(runtime_binding_complete=True, runtime_configuration_count=50, duration_batches=5,
                protocols=protocols, files=sorted(first), replay_bytewise_equal=True, tests_run=len(checks),
                bundle={'path': str(bundle), 'bytes': bundle.stat().st_size, 'sha256': hashlib.sha256(bundle.read_bytes()).hexdigest()})
        state['complete'] = True
    except Exception as error:
        state.update(error=str(error), traceback=traceback.format_exc())
    (out/'result.json').write_bytes(encoded(state))
    print(json.dumps({k: v for k, v in state.items() if k not in ('source_records', 'files', 'traceback')}, ensure_ascii=False))
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
