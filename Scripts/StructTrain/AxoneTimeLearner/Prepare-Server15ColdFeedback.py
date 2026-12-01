"""Freeze revised AX-only admissions and the cold feedback gate on .15."""
from __future__ import annotations
import argparse
import ast
import base64
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import zipfile

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH = 'work/axone_timelearner/37-all-span-local-runtime'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
OWN = [SCRIPTS+n for n in ('Prepare-Server15ColdFeedback.py', 'Validate-Server15ColdFeedback.ps1',
    'Analyze-Server15ColdFeedback.py', 'Analyze-Server15LocalM4Study.py', 'bind_main_axone_training.py',
    'Run-Server15NativeGate.py', 'Seal-Server15Attempt.py')]
OWN += ['Docs/StructTrain/AxoneTimeLearner/ColdFeedbackInitializationProtocol.ru.md',
        'Rdk/Core/Engine/UContainer.cpp', 'Tests/Integration/Libraries/Test_PulseLib_CompositeTraining.cpp',
        SCRIPTS+'generate_all_span_local_m4_runtime.py']
PAIRS = [('P5-local-m4-training-v6', 'P5-local-m4-training-v7'),
         ('P4-main-axone-admission-v3', 'P4-main-axone-admission-v4'),
         ('P6-main-axone-evaluation-admission-v6', 'P6-main-axone-evaluation-admission-v7')]


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()


def git(repo, *args, payload=None):
    env = dict(os.environ, GIT_CONFIG_COUNT='2', GIT_CONFIG_KEY_0='gc.auto', GIT_CONFIG_VALUE_0='0',
               GIT_CONFIG_KEY_1='maintenance.auto', GIT_CONFIG_VALUE_1='false')
    p = subprocess.run([GIT, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repo), *args],
                       input=payload, capture_output=True, env=env)
    if p.returncode:
        raise RuntimeError(p.stderr.decode('utf-8', errors='replace')[-4000:])
    return p.stdout


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit', required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(); sys.dont_write_bytecode = True
    assert socket.gethostname().upper() == 'AQUA3060'
    assert len(a.root_commit) == 40 and all(c in '0123456789abcdef' for c in a.root_commit)
    out = a.output.resolve(); assert out.is_relative_to(CONTROL) and not out.exists(); out.mkdir()
    state = {'kind': 'axone_cold_feedback_source_preparation', 'schema_version': 1, 'complete': False,
             'models_executed': False, 'native_build_started': False, 'root_commit': a.root_commit,
             'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git(ROOT, 'fetch', '--quiet', '--no-recurse-submodules', 'origin', BRANCH)
        modules = {}
        for prefix in ('Bin', 'Libraries/Nmsdk-PulseLib', 'Rdk'):
            git(ROOT/prefix, 'fetch', '--quiet', '--no-recurse-submodules', 'origin', BRANCH)
            modules[prefix] = git(ROOT, 'ls-tree', a.root_commit, prefix).decode().split()[2]
        recipes = [json.loads(git(ROOT/'Bin', 'show', modules['Bin']+':'+BASE[4:]+old+'.json'))
                   for old, _ in PAIRS]
        names = set(OWN)
        for recipe in recipes:
            names.update(r['workspace_path'] for r in recipe['source_records'])
        groups = {}
        for name in sorted(names):
            repo, head, relative = ROOT, a.root_commit, name
            for prefix, head0 in modules.items():
                if name.startswith(prefix+'/'):
                    repo, head, relative = ROOT/prefix, head0, name[len(prefix)+1:]; break
            groups.setdefault((repo, head), []).append((name, relative))
        records = {}; parsed = {'python': 0, 'powershell': 0}
        for (repo, head), rows in groups.items():
            tree = git(repo, 'ls-tree', '-r', '-z', head)
            blobs = {entry.split(b'\t', 1)[1].decode(): entry.split(b'\t', 1)[0].split()[2].decode()
                     for entry in tree.split(b'\0') if entry and b' blob ' in entry.split(b'\t', 1)[0]}
            wants = sorted({blobs[relative] for _, relative in rows})
            git(repo, '-c', 'fetch.negotiationAlgorithm=noop', 'fetch', '--quiet', '--no-tags',
                '--no-write-fetch-head', '--no-auto-maintenance', '--recurse-submodules=no',
                '--filter=blob:none', 'origin', '--stdin', payload=('\n'.join(wants)+'\n').encode())
            raw = git(repo, 'cat-file', '--batch', payload=''.join(head+':'+rel+'\n' for _, rel in rows).encode())
            offset = 0
            for name, _ in rows:
                end = raw.index(b'\n', offset); header = raw[offset:end].split()
                assert len(header) == 3 and header[1] == b'blob'
                size = int(header[2]); content = raw[end+1:end+1+size]; offset = end+size+2
                assert len(content) == size and raw[offset-1:offset] == b'\n'
                if name.endswith('.py'):
                    ast.parse(content, filename=name); parsed['python'] += 1
                if name.endswith('.ps1') or name in OWN:
                    path = out/'source'/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(content)
                if name.endswith('.ps1'):
                    script = "$t=$null;$e=$null;[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$t,[ref]$e)|Out-Null;if($e.Count){$e|Out-String|Write-Output;exit 1}"
                    code = base64.b64encode(script.encode('utf-16le')).decode()
                    check = subprocess.run(['powershell.exe', '-NoProfile', '-EncodedCommand', code], capture_output=True, text=True)
                    assert check.returncode == 0, check.stdout+check.stderr
                    parsed['powershell'] += 1
                canonical = content.replace(b'\r\n', b'\n')
                records[name] = {'workspace_path': name, 'canonical_lf_bytes': len(canonical),
                                 'canonical_lf_sha256': hashlib.sha256(canonical).hexdigest()}
            assert offset == len(raw)
        generated = out/'generated'; summaries = []; files = []

        def save(name, value):
            content = encoded(value); assert content == encoded(json.loads(content)) and len(content) <= 1024**2
            path = generated/BASE/(name+'.json'); path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(content)
            files.append(BASE+name+'.json')
            summaries.append({'protocol_id': name, 'cases': len(value['expected_test_ids']), 'bytes': len(content),
                'sha256': hashlib.sha256(content).hexdigest(), 'source_records': len(value['source_records']),
                'replay_bytewise_equal': True})

        for recipe, (old, new) in zip(recipes, PAIRS):
            value = dict(recipe, protocol_id=new, previous_protocol_id=old,
                         preparation_source_commit=a.root_commit, models_executed=False, scientific_result=None)
            value['source_records'] = [records[n] for n in sorted({r['workspace_path'] for r in recipe['source_records']} | set(OWN))]
            if new.startswith('P5-'):
                assert len(value['expected_test_ids']) == 12
                value.update(revision='Keep deferred paired dendritic study out of the AX target; compile five-span P5 support without executing unbound configurations.',
                    cold_initialization_protocol_id='P5-local-m4-initialization-v3',
                    required_new_artifact='cold-initialization.json', span_ms=25, all_spans_covered=False)
            else:
                assert len(value['expected_test_ids']) == 9
                if new.startswith('P4-'):
                    assert value['scope'] == 'declaration_decoder_only_no_model_calculation'
                    value['model_calculate_called_by_tests'] = False
                else:
                    assert value['model_calculate_called_by_tests'] is False
                value['current_scope'] = 'Axone-only; no new dendritic training or cross-method comparison.'
            if new.startswith('P4-'):
                value['active_required_training_analysis_ids'] = [
                    'foundation-full-6d672d96-01-integration-analysis-01',
                    'passive-transfer-full-9db86b41-01-analysis-01',
                    'common-conditions-full-89d084b1-01-kernel-analysis-01']
                value['historical_source_prototypes_rebound_before_execution'] = True
            save(new, value)
        p5 = recipes[0]
        ids = [s.replace('MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph',
                         'ConstructsCompleteColdGraphWithoutCalculation') for s in p5['expected_test_ids'] if s.startswith('P5LocalM4/')]
        assert len(ids) == len(set(ids)) == 11
        save('P5-local-m4-initialization-v3', {
            'kind': 'axone_local_m4_initialization_contract', 'schema_version': 1,
            'protocol_id': 'P5-local-m4-initialization-v3', 'test_target': 'Test_PulseLib_StorageComponents',
            'source_records': [records[n] for n in sorted({r['workspace_path'] for r in p5['source_records']} | set(OWN))],
            'expected_test_ids': ids, 'preparation_source_commit': a.root_commit,
            'runtime_execution_allowed': True, 'model_calculate_called_by_tests': False,
            'training_performed': False, 'classification_evaluated': False,
            'maximum_wall_seconds': 600, 'maximum_memory_bytes': 4*1024**3,
            'maximum_expected_primary_bytes': 128*1024**2, 'models_executed': False,
            'scope': 'Eleven cold construction cases of the existing 25 ms engineering pilot; no duration-coverage result.'})
        bundle = out/'cold-feedback-protocols-v1.zip'
        with zipfile.ZipFile(bundle, 'x', zipfile.ZIP_DEFLATED) as z:
            for name in files:
                z.write(generated/name, name)
        state.update(complete=True, source_modules=modules, parsed_sources=parsed, protocols=summaries,
                     unique_source_records=len(records), files=files,
                     bundle={'path': str(bundle), 'bytes': bundle.stat().st_size,
                             'sha256': hashlib.sha256(bundle.read_bytes()).hexdigest()})
    except Exception as error:
        state.update(error=str(error), traceback=traceback.format_exc())
    (out/'result.json').write_bytes(encoded(state))
    print(json.dumps({k: v for k, v in state.items() if k not in ('traceback', 'files')}, ensure_ascii=False))
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
