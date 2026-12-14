"""Pin P6 reader packages before inspecting historical SDKs; no Native launch."""
import argparse
import importlib
import importlib.util
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
from types import SimpleNamespace

FROZEN_COMMIT = '41f4f1c4632c520791c84e19d747b8e751b0d879'
FROZEN_ROOT = Path(r'C:\Projects\nmsdk-axone-sdks\41f4f1c4')
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
ENTRIES = {'pipeline': 'run_all_span_local_evaluation_pipeline.py',
           'audit': 'Analyze-Server15AllSpanLocalEvaluation.py',
           'summary': 'Analyze-Server15AllSpanLocalEvaluationSummary.py',
           'probe': 'run_all_span_local_evaluation_pipeline.py'}


def need(value, reason):
    if not value:raise RuntimeError('P6_bootstrap_'+reason)


def git(repo, *args):
    p = subprocess.run([GIT, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
        '-C', str(repo), *args], capture_output=True, timeout=120)
    need(p.returncode == 0, 'git:'+p.stderr.decode(errors='replace')[-1000:])
    return p.stdout


def published(producer):
    need(re.fullmatch('[0-9a-f]{40}', producer), 'producer_commit')
    need(git(CACHE, 'show', producer+':'+SCRIPTS+Path(__file__).name) == Path(__file__).read_bytes(),
         'unpublished_bootstrap_bytes')
    need(git(FROZEN_ROOT, 'rev-parse', 'HEAD').decode().strip() == FROZEN_COMMIT and
        not git(FROZEN_ROOT, 'status', '--porcelain', '--untracked-files=all').strip(), 'frozen_root_changed')


def pin_packages():
    # AxoneTimeLearner is a regular package. Without this early import an
    # older SDK prepended by provenance readback can capture its __path__.
    sys.path.insert(0, str(FROZEN_ROOT))
    sys.path.insert(0, str(FROZEN_ROOT/SCRIPTS))
    paths = {}
    for package in ('Scripts.StructTrain.TimeLearner', 'Scripts.StructTrain.AxoneTimeLearner'):
        value = importlib.import_module(package)
        actual = Path(value.__file__).resolve(strict=True)
        expected = FROZEN_ROOT/Path(*package.split('.'))/'__init__.py'
        need(actual == expected, 'package_captured_from_another_sdk:'+package)
        paths[package] = str(actual)
    bundle = importlib.import_module('Scripts.StructTrain.AxoneTimeLearner.native_input_bundle')
    need(Path(bundle.__file__).resolve(strict=True) == FROZEN_ROOT/SCRIPTS/'native_input_bundle.py',
         'input_bundle_from_another_sdk')
    return paths


def load_entry(role):
    entry = FROZEN_ROOT/SCRIPTS/ENTRIES[role]
    spec = importlib.util.spec_from_file_location('P6_frozen_bootstrap_'+role, entry)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def probe(module, before):
    # Inspect the genuine P5 lineage and existing sealed P6 result. This does
    # not run the physical model or perform the full independent audit.
    args = SimpleNamespace(source_root=FROZEN_ROOT, root_commit=FROZEN_COMMIT,
        data_root=DATA, condition_id='span25_hetero_activity_frozen')
    context = module.context(args)
    native = module.verified_native(context, DATA/'Seals'/context.attempt/'pointer.archive.json',
                                    FROZEN_COMMIT, args.condition_id)
    after = pin_packages()
    need(before == after, 'package_changed_after_historical_lineage')
    return {'kind': 'axone_P6_frozen_reader_import_probe', 'analysis_complete': True,
        'frozen_commit': FROZEN_COMMIT, 'case_id': args.condition_id,
        'native_manifest_sha256': native['pointer']['manifest']['sha256'],
        'packages_before': before, 'packages_after': after, 'models_executed': False,
        'full_independent_evaluation_audit_complete': False, 'primary_claims_changed': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--producer-commit', required=True)
    parser.add_argument('--entry', required=True, choices=ENTRIES)
    parser.add_argument('arguments', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
    published(args.producer_commit)
    packages = pin_packages()
    module = load_entry(args.entry)
    if args.entry == 'probe':
        need(not args.arguments, 'probe_arguments')
        print(json.dumps(probe(module, packages)))
        published(args.producer_commit)
        return 0
    forwarded = args.arguments[1:] if args.arguments[:1] == ['--'] else args.arguments
    need(forwarded and all(type(value) is str for value in forwarded), 'explicit_frozen_reader_arguments')
    if args.entry == 'pipeline':
        original = module.OwnedWorker
        def bounded_reader(**options):
            need(Path(options['entry']).resolve(strict=True) == FROZEN_ROOT/SCRIPTS/ENTRIES['audit'] and
                 options['python'] == sys.executable, 'unexpected_child_entry')
            options = dict(options, entry=Path(__file__).resolve(strict=True), arguments=[
                '--producer-commit', args.producer_commit, '--entry', 'audit', '--', *options['arguments']])
            # The real OwnedWorker captures this bootstrap's exact entry and
            # forwarded arguments. No result or source provenance is forged.
            return original(**options)
        module.OwnedWorker = bounded_reader
    sys.argv = [str(FROZEN_ROOT/SCRIPTS/ENTRIES[args.entry]), *forwarded]
    print(json.dumps({'kind': 'axone_P6_frozen_reader_bootstrap', 'producer_commit': args.producer_commit,
        'frozen_commit': FROZEN_COMMIT, 'entry': ENTRIES[args.entry], 'packages': packages,
        'bootstrap_executes_native': False}), flush=True)
    code = module.main()
    published(args.producer_commit)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
