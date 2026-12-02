"""Qualify exhaustive P7 schedules and event rules from exact Git blobs on .15."""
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
BRANCH = 'work/axone_timelearner/98-robustness-execution'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(repo, *args):
    result = subprocess.run([GIT, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                             '-C', str(repo), *args], capture_output=True)
    need(result.returncode == 0, result.stderr.decode(errors='replace')[-2500:])
    return result.stdout


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-commit', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--require-published-plans', action='store_true')
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    need(socket.gethostname().upper() == 'AQUA3060' and os.name == 'nt' and
         re.fullmatch('[0-9a-f]{40}', args.root_commit), 'P7_execution_source_requires_server15')
    output = args.output.resolve()
    need(output.is_relative_to(CONTROL) and not output.exists(), 'P7_execution_fresh_source_namespace')
    output.mkdir()
    result = {'kind': 'axone_robustness_execution_source_preparation', 'schema_version': 1,
              'root_commit': args.root_commit, 'branch': BRANCH, 'analysis_complete': False,
              'models_executed': False, 'native_build_started': False,
              'parent_models_bound': False, 'event_tests_use_fixtures_only': True,
              'producer_sha256': sha(Path(__file__).read_bytes()), 'checks': []}
    try:
        git(ROOT, 'fetch', '--quiet', '--no-recurse-submodules', 'origin', BRANCH)
        git(ROOT, 'merge-base', '--is-ancestor', args.root_commit, 'origin/'+BRANCH)
        modules = {name: git(ROOT, 'ls-tree', args.root_commit, name).decode().split()[2]
                   for name in ('Bin', 'Libraries/Nmsdk-PulseLib', 'Rdk')}
        for name in modules:
            git(ROOT/name, 'fetch', '--quiet', '--no-recurse-submodules', 'origin', BRANCH)
        names = [SCRIPTS+name for name in (
            'robustness_execution_plan.py', 'test_robustness_execution_plan.py',
            'Prepare-Server15RobustnessExecutionSource.py', 'test_all_span_robustness_source.py',
            'Seal-Server15Attempt.py')]
        names.append(BASE+'/P7/all-spans-robustness-source-v1/manifest.json')
        for span in (25, 50, 100, 200, 480):
            names.extend([BASE+f'/P7/all-spans-robustness-source-v1/span{span}_f20000.json',
                          BASE+f'/P6/main-inputs-v1/span{span}_f20000.json'])
        source = output/'source'
        records = []
        for name in names:
            repo, head, relative = ROOT, args.root_commit, name
            if name.startswith('Bin/'):
                repo, head, relative = ROOT/'Bin', modules['Bin'], name[4:]
            raw = git(repo, 'show', head+':'+relative)
            path = source/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            if name.endswith('.py'):
                ast.parse(raw, filename=name)
            records.append({'workspace_path': name, 'repository_commit': head,
                            'bytes': len(raw), 'sha256': sha(raw)})
        need((source/SCRIPTS/'Prepare-Server15RobustnessExecutionSource.py').read_bytes() ==
             Path(__file__).read_bytes(), 'P7_execution_unpublished_producer')
        before = {p.relative_to(source).as_posix(): sha(p.read_bytes())
                  for p in source.rglob('*') if p.is_file()}
        inputs = load('p7_execution_independent_input_audit', source/SCRIPTS/'test_all_span_robustness_source.py')
        for span in (25, 50, 100, 200, 480):
            corpus = json.loads((source/(BASE+f'/P7/all-spans-robustness-source-v1/span{span}_f20000.json')).read_bytes())
            original_raw = (source/(BASE+f'/P6/main-inputs-v1/span{span}_f20000.json')).read_bytes()
            parent = corpus['parent_corpus_record']
            need(parent['bytes'] == len(original_raw) and parent['sha256'] == sha(original_raw),
                 'P7_execution_original_input_record_changed')
            inputs.audit(corpus, json.loads(original_raw))
        result['checks'].append({'id': 'all_five_existing_corpora_independently_validated', 'passed': True})
        plan = load('p7_execution_source_generator', source/SCRIPTS/'robustness_execution_plan.py')
        first = plan.generate(source, output/'generated')
        second = plan.generate(source, output/'replay')
        need(first == second and len(first) == 6, 'P7_execution_nonreproducible_schedules')
        result['checks'].append({'id': 'all_six_execution_source_files_reproduced_bytewise', 'passed': True})
        if args.require_published_plans:
            for name, raw in first.items():
                need(raw == git(ROOT/'Bin', 'show', modules['Bin']+':'+name[4:]),
                     'P7_execution_published_plan_changed')
            result['checks'].append({'id': 'all_six_published_plans_match_exact_Git_bytes', 'passed': True})
        environment = dict(os.environ, AXONE_ROBUSTNESS_SOURCE_ROOT=str(source))
        test = subprocess.run([sys.executable, '-I', '-S', '-B',
                               str(source/SCRIPTS/'test_robustness_execution_plan.py')],
                              capture_output=True, env=environment, timeout=180)
        (output/'unit-tests.stdout.log').write_bytes(test.stdout)
        (output/'unit-tests.stderr.log').write_bytes(test.stderr)
        need(test.returncode == 0 and b'Ran 16 tests' in test.stderr and b'skipped' not in test.stderr,
             'P7_execution_tests_failed:'+test.stderr.decode(errors='replace')[-5000:])
        result['checks'].append({'id': 'schedule_and_event_attribution_unit_tests', 'passed': True, 'tests': 16})
        need(before == {p.relative_to(source).as_posix(): sha(p.read_bytes())
                        for p in source.rglob('*') if p.is_file()}, 'P7_execution_qualified_source_changed')
        manifest = json.loads(first[plan.OUTPUT+'/manifest.json'])
        result.update(source_records=records, module_commits=modules, plans=manifest['plans'],
                      source_configs=len(first), require_published_plans=args.require_published_plans)
        bundle = output/'robustness-execution-source-v1.zip'
        with zipfile.ZipFile(bundle, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
            for name, raw in sorted(first.items()):
                item = zipfile.ZipInfo(name, (2026, 12, 2, 0, 0, 0))
                item.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(item, raw)
        result['bundle'] = {'path': str(bundle), 'bytes': bundle.stat().st_size,
                            'sha256': sha(bundle.read_bytes())}
        result['analysis_complete'] = True
    except Exception:
        result['failure'] = traceback.format_exc()
    (output/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2,
                                               allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({k: result.get(k) for k in ('analysis_complete', 'root_commit', 'source_configs', 'failure')}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
