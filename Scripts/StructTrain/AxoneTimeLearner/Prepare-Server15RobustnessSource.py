"""Read exact Git blobs, generate and independently check P7 source data on .15."""
from __future__ import annotations
import argparse
import ast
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
import zipfile

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH = 'work/axone_timelearner/42-five-duration-robustness'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'


def need(value, reason):
    if not value:
        raise ValueError(reason)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def git(repo, *args):
    env = dict(os.environ, GIT_CONFIG_COUNT='2', GIT_CONFIG_KEY_0='gc.auto', GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto', GIT_CONFIG_VALUE_1='false')
    p = subprocess.run([GIT, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repo), *args],
        capture_output=True, env=env)
    need(p.returncode == 0, p.stderr.decode(errors='replace')[-2000:])
    return p.stdout


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit', required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    sys.dont_write_bytecode = True
    need(socket.gethostname().upper() == 'AQUA3060' and re.fullmatch('[0-9a-f]{40}', a.root_commit), 'P7_server15_exact_root_required')
    out = a.output.resolve()
    need(out.is_relative_to(CONTROL) and not out.exists(), 'P7_fresh_source_namespace_required')
    out.mkdir()
    result = {'kind': 'axone_all_spans_robustness_source_preparation', 'schema_version': 1,
        'analysis_complete': False, 'models_executed': False, 'native_controller_started': False,
        'runtime_binding_created': False, 'cpp_compiled_or_native_tests_executed': False,
        'root_commit': a.root_commit, 'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'checks': []}
    try:
        git(ROOT, 'fetch', '--quiet', '--no-recurse-submodules', 'origin', BRANCH)
        git(ROOT, 'merge-base', '--is-ancestor', a.root_commit, 'origin/'+BRANCH)
        modules = {name: git(ROOT, 'ls-tree', a.root_commit, name).decode().split()[2]
            for name in ('Bin', 'Libraries/Nmsdk-PulseLib', 'Rdk')}
        git(ROOT/'Bin', 'fetch', '--quiet', '--no-recurse-submodules', 'origin', BRANCH)
        git(ROOT/'Libraries/Nmsdk-PulseLib', 'fetch', '--quiet', '--no-recurse-submodules', 'origin', BRANCH)
        source = out/'source'
        source.mkdir()
        names = [SCRIPTS+name for name in ('Prepare-Server15RobustnessSource.py',
            'generate_all_span_robustness_source.py', 'test_all_span_robustness_source.py', 'generate_common_input_corpus.py')]
        names += ['Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-inputs-v1/span'+str(span)+'_f20000.json'
            for span in (25, 50, 100, 200, 480)]
        names += ['CMakeLists.txt', 'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp',
            SCRIPTS+'Run-Server15NativeGate.py',
            'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneNativeReadout.h',
            'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneNativeReadout.cpp',
            'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneRecognitionCapture.cpp']
        records = []
        for name in names:
            repo, head, relative = ROOT, a.root_commit, name
            for prefix, module_head in modules.items():
                if name.startswith(prefix+'/'):
                    repo, head, relative = ROOT/prefix, module_head, name[len(prefix)+1:]
                    break
            raw = git(repo, 'show', head+':'+relative)
            path = source/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            if name.endswith('.py'):
                ast.parse(raw, filename=name)
            records.append({'workspace_path': name, 'repository_commit': head, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
        need((source/SCRIPTS/'Prepare-Server15RobustnessSource.py').read_bytes() == Path(__file__).read_bytes(),
            'P7_uncommitted_preparation_producer')
        gen = load(source/SCRIPTS/'generate_all_span_robustness_source.py', 'p7_source_generator')
        tests = load(source/SCRIPTS/'test_all_span_robustness_source.py', 'p7_source_independent_checks')
        first = gen.generate(source, out/'generated')
        second = gen.generate(source, out/'replay')
        need(first == second and len(first) == 7, 'P7_nonreproducible_source_configs')
        result['checks'].append({'id': 'reproduce_five_corpora_manifest_and_native_contract_exact_bytes', 'passed': True})
        for span in gen.SPANS:
            corpus = json.loads(first[gen.OUTPUT+f'/span{span}_f20000.json'])
            original = json.loads((source/(gen.BASE+f'/P6/main-inputs-v1/span{span}_f20000.json')).read_bytes())
            tests.audit(corpus, original)
            result['checks'].append({'id': 'independent_span'+str(span)+'_data_and_stream_invariants', 'passed': True})
            if span == 25:
                result['checks'].extend(tests.mutation_checks(corpus, original))
        manifest = json.loads(first[gen.OUTPUT+'/manifest.json'])
        native = json.loads(first[gen.ENGINEERING_PATH])
        cpp = (source/'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp').read_text(encoding='utf-8')
        declared = ['AxoneReadoutCheck.'+name for name in re.findall(r'TEST_F\(AxoneReadoutCheck,\s*(\w+)\)', cpp)]
        need(declared == native['expected_test_ids'] and len(declared) == 10, 'P7_native_inventory_not_actual_cpp')
        gate = load(source/SCRIPTS/'Run-Server15NativeGate.py', 'p7_native_gate_source_checks')
        need(gate.declared_tests(native, '', 'all') == declared, 'P7_native_gate_does_not_accept_contract')
        result['checks'].append({'id': 'ten_declared_native_ids_match_actual_cpp_and_gate', 'passed': True})
        for record in native['source_records']:
            raw = (source/record['workspace_path']).read_bytes().replace(b'\r\n', b'\n')
            need(len(raw) == record['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest() == record['canonical_lf_sha256'],
                'P7_native_code_declaration_mismatch')
        result['checks'].append({'id': 'native_contract_binds_exact_source_bytes_without_executing_cpp', 'passed': True})
        result.update(analysis_complete=True, python_ast_checked=5, source_records=records, source_modules=modules,
            source_files=len(first), corpora=manifest['corpora'], spans_ms=manifest['spans_ms'],
            stream_conditions=240, stream_pattern_presentations_per_family_of_five_models=1920,
            finite_grid_unique_inputs_at_25ms_0_5percent=24, repeated_presentations_are_independent_samples=False)
        bundle = out/'all-span-robustness-source-v1.zip'
        with zipfile.ZipFile(bundle, 'x', compression=zipfile.ZIP_DEFLATED) as z:
            for name, raw in sorted(first.items()):
                item = zipfile.ZipInfo(name, (2026, 11, 30, 0, 0, 0))
                item.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(item, raw)
        result['bundle'] = {'path': str(bundle), 'bytes': bundle.stat().st_size, 'sha256': hashlib.sha256(bundle.read_bytes()).hexdigest()}
    except Exception:
        result['failure'] = traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({'analysis_complete': result['analysis_complete'], 'checks': len(result['checks']),
        'models_executed': False, 'result': str(out/'result.json'), 'failure': result.get('failure')}, ensure_ascii=False))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
