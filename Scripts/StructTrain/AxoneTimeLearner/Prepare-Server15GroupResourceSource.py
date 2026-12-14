"""Freeze and test group resource arithmetic on .15, without native processes."""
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

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH = 'work/axone_timelearner/54-group-resource-policy'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
PROFILE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/group-execution-source-v1/resource-profile.json'
OWN = [SCRIPTS+n for n in ('group_resource_plan.py', 'test_group_resource_plan.py',
                           'Prepare-Server15GroupResourceSource.py')]
OWN += ['Docs/StructTrain/AxoneTimeLearner/GroupResourceProtocol.ru.md', PROFILE]


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()


def git(repo, *args):
    env = dict(os.environ, GIT_CONFIG_COUNT='2', GIT_CONFIG_KEY_0='gc.auto', GIT_CONFIG_VALUE_0='0',
               GIT_CONFIG_KEY_1='maintenance.auto', GIT_CONFIG_VALUE_1='false')
    result = subprocess.run([GIT, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repo), *args],
                            capture_output=True, env=env, timeout=300)
    need(result.returncode == 0, 'group_source_git:'+result.stderr.decode(errors='replace')[-2000:])
    return result.stdout


def records(source):
    return [{'workspace_path': str(p.relative_to(source)).replace('\\','/'), 'bytes': p.stat().st_size,
             'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
            for p in sorted(source.rglob('*')) if p.is_file()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-commit', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); sys.dont_write_bytecode = True
    need(socket.gethostname().upper() == 'AQUA3060' and
         re.fullmatch('[0-9a-f]{40}', args.root_commit), 'group_source_server_and_commit')
    out = args.output.resolve()
    need(out.is_relative_to(CONTROL) and not out.exists(), 'group_source_fresh_output')
    out.mkdir(); source = out/'source'; source.mkdir()
    result = {'kind': 'axone_group_resource_source_preparation', 'schema_version': 1,
        'source_preparation_complete': False, 'root_commit': args.root_commit,
        'models_executed': False, 'native_build_started': False, 'group_execution_accepted': False,
        'actual_group_admission_performed': False, 'resources_reserved': False,
        'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git(ROOT, 'fetch', '--quiet', '--no-recurse-submodules', 'origin', BRANCH)
        git(ROOT, 'merge-base', '--is-ancestor', args.root_commit, 'origin/'+BRANCH)
        bin_head = git(ROOT, 'ls-tree', args.root_commit, 'Bin').decode().split()[2]
        git(ROOT/'Bin', 'fetch', '--quiet', '--no-recurse-submodules', 'origin', BRANCH)
        for name in OWN:
            repo, head, relative = (ROOT/'Bin', bin_head, name[4:]) if name.startswith('Bin/') else (ROOT, args.root_commit, name)
            raw = git(repo, 'show', head+':'+relative)
            if name.endswith('.py'): ast.parse(raw, filename=name)
            destination = source/name; destination.parent.mkdir(parents=True, exist_ok=True); destination.write_bytes(raw)
        need((source/SCRIPTS/'Prepare-Server15GroupResourceSource.py').read_bytes() == Path(__file__).read_bytes(),
             'group_source_preparer_bytes')
        before = records(source)
        sys.path.insert(0, str(source/SCRIPTS))
        spec = importlib.util.spec_from_file_location('group_source_tests', source/SCRIPTS/'test_group_resource_plan.py')
        tests = importlib.util.module_from_spec(spec); spec.loader.exec_module(tests)
        profile = json.loads((source/PROFILE).read_bytes())
        need(profile == tests.PROFILE, 'group_profile_config_and_unit_fixture_disagree')
        run = subprocess.run([sys.executable, '-I', '-S', '-B', str(source/SCRIPTS/'test_group_resource_plan.py')],
                             capture_output=True, timeout=120)
        (out/'unit.stdout.log').write_bytes(run.stdout); (out/'unit.stderr.log').write_bytes(run.stderr)
        count = re.search(rb'Ran (\d+) tests', run.stderr)
        need(run.returncode == 0 and count is not None and int(count[1]) == 18 and b'skipped=' not in run.stderr,
             'group_resource_unit_failure:'+run.stderr.decode(errors='replace')[-4000:])
        need(records(source) == before, 'group_source_namespace_changed')
        result.update(source_preparation_complete=True, unit_tests=int(count[1]), source_records=before,
                      profile=profile, bin_commit=bin_head, native_worker_lock_touched=False)
    except Exception:
        result['error'] = traceback.format_exc()
    (out/'result.json').write_bytes(encoded(result))
    print(json.dumps({key: result.get(key) for key in ('source_preparation_complete','unit_tests','group_execution_accepted','error')}))
    return 0 if result['source_preparation_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
