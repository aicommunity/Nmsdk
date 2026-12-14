"""Qualify the new startup boundary with actual MSVC syntax, without Native."""
import ast
import ctypes
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
BUILD = Path(r'C:\Projects\nmsdk-axone-builds\2d04abb4-axone-shared-release-01')
OWN = C / 'interleaved-startup305-source-03'
OWNER = C / 'interleaved-startup305-owner-03'
REVIEW = D / 'Reviews/interleaved-startup305-source-03'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
os.environ['GIT_NO_LAZY_FETCH'] = '1'
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

ROOT_BASE = '4860e3b1db0ddcc8705e8ba00d5b626109b4389d'
PULSE_BASE = '67de11685dbbdbf6da35a5507b976c165af7474a'
PULSE_NEW = '20ba64b25c398c3c7c57d77d3eebcd8b6073463e'
TEST = 'Tests/Integration/Support/AxoneArborInterleavedTrainingChecks.inc'
CPP = 'Core/TimeLearner/AxoneArborInterleavedTraining.cpp'
UNIT = 'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'
HELPER = 'Scripts/StructTrain/AxoneTimeLearner/Operations/native175-repair-284/qualify-bank-feedback-285.py'
PROTOCOL = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-interleaved-startup-packets-source-v1.json'
NEW_TESTS = (
    'DifferentManagedPacketsAreSelectedBeforeSessionInitialization',
    'DifferentLocalPacketsAreSelectedBeforeSessionInitialization',
    'DifferentMixedPacketsAreSelectedBeforeSessionInitialization',
    'AForeignPacketBeforeStartIsRejectedBeforeControllerAttachment',
)


def small(path):
    path = Path(path)
    assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as f:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(f, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()
    assert len(raw) <= 1024**2
    Path(path).write_bytes(raw)


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                                   '-C', str(repo), *args], creationflags=0x08000000)


def tree(repo, commit, prefix):
    result = {}
    for row in git(repo, 'ls-tree', '-r', '-z', commit, '--', prefix).split(b'\0'):
        if row:
            meta, name = row.split(b'\t', 1)
            mode, kind, oid = meta.decode().split()
            assert mode in ('100644', '100755') and kind == 'blob'
            result[name.decode()] = oid
    return result


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def worker():
    REVIEW.mkdir(exist_ok=False)
    state = dict(kind='axone_interleaved_startup305_source_and_syntax', finished=False, complete=False,
                 models_executed=False, native_tests_executed=False, object_files_emitted=False,
                 runtime_linked=False, full_P8_accepted=False, syntax=[])
    try:
        own = small(OWN / 'source.json')
        assert record(__file__) == own['entry_record']
        prior_owner = small(C / 'interleaved-startup305-owner-01/result.json')
        prior = small(D / 'Reviews/interleaved-startup305-source-01/verification.json')
        assert prior_owner['finished'] and not prior_owner['complete'] and prior['finished'] and not prior['complete']
        assert prior_owner['owned_job']['all_processes_closed'] and prior_owner['owned_job']['returncode'] == 1
        assert not prior_owner['owned_job']['descendants_terminated'] and prior['syntax'] == []
        assert ROOT_BASE in prior['error'] and 'ls-tree' in prior['error']
        state['prior_precompiler_refusal'] = dict(
            owner=record(C / 'interleaved-startup305-owner-01/result.json'),
            verification=record(D / 'Reviews/interleaved-startup305-source-01/verification.json'),
            compiler_repeated=False, original_failure_preserved=True)
        prior02_owner = small(C / 'interleaved-startup305-owner-02/result.json')
        prior02 = small(D / 'Reviews/interleaved-startup305-source-02/verification.json')
        assert prior02_owner['finished'] and not prior02_owner['complete'] and prior02['finished'] and not prior02['complete']
        assert prior02_owner['owned_job']['all_processes_closed'] and prior02_owner['owned_job']['returncode'] == 1
        assert not prior02_owner['owned_job']['descendants_terminated'] and prior02['syntax'] == []
        assert 'test_text.count' in prior02['error']
        state['prior_fixture_count_refusal'] = dict(
            owner=record(C / 'interleaved-startup305-owner-02/result.json'),
            verification=record(D / 'Reviews/interleaved-startup305-source-02/verification.json'),
            compiler_repeated=False, original_failure_preserved=True)
        for item in own['packs']:
            path = C / item['name']
            assert record(path) == {k: item[k] for k in ('bytes', 'sha256')}
            repo = CACHE / item['repository'] if item['repository'] else CACHE
            with path.open('rb') as f:
                result = subprocess.run([str(GIT), '-C', str(repo), 'index-pack', '--stdin'],
                                        stdin=f, capture_output=True, creationflags=0x08000000)
            assert result.returncode == 0
        root = own['root_commit']
        assert git(CACHE, 'show', root + ':' + own['workspace_path']) == Path(__file__).read_bytes()
        ast.parse(Path(__file__).read_bytes())
        before = {name: source_closure(SDK.parent / name)
                  for name in ('2d04abb4', '4429c5d8', '3fad7436', '732244a2', 'ce7def2e')}
        pulse_repo = CACHE / 'Libraries/Nmsdk-PulseLib'
        assert git(CACHE, 'rev-parse', root + ':Libraries/Nmsdk-PulseLib').decode().strip() == PULSE_NEW
        old_tests, tests = tree(CACHE, ROOT_BASE, 'Tests/Integration'), tree(CACHE, root, 'Tests/Integration')
        assert {k for k in set(old_tests) | set(tests) if old_tests.get(k) != tests.get(k)} == {TEST}
        old_core, core = tree(pulse_repo, PULSE_BASE, 'Core'), tree(pulse_repo, PULSE_NEW, 'Core')
        assert {k for k in set(old_core) | set(core) if old_core.get(k) != core.get(k)} == {CPP}
        # All headers and all other production implementation remain the exact
        # accepted bank-control source, so retained SDK include paths are valid.
        assert before['2d04abb4']['Libraries/Nmsdk-PulseLib']['head'] == PULSE_BASE
        source = REVIEW / 'source'
        records = []
        for workspace, raw in [(name, git(CACHE, 'cat-file', 'blob', oid)) for name, oid in tests.items()] + [
                ('Libraries/Nmsdk-PulseLib/' + CPP, git(pulse_repo, 'show', PULSE_NEW + ':' + CPP)),
                (HELPER, git(CACHE, 'show', ROOT_BASE + ':' + HELPER))]:
            path = source / workspace
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            records.append(dict(workspace_path=workspace, **record(path)))
        protocol_raw = git(CACHE / 'Bin', 'show', own['bin_commit'] + ':' + PROTOCOL)
        protocol = json.loads(protocol_raw)
        assert protocol['new_native_tests'] == list(NEW_TESTS) and protocol['pulse_source_commit'] == PULSE_NEW
        assert protocol['runtime_execution_allowed'] is False and protocol['models_executed'] is False
        path = source / 'Bin' / PROTOCOL
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(protocol_raw)
        records.append(dict(workspace_path='Bin/' + PROTOCOL, **record(path)))
        test_text = (source / TEST).read_text()
        assert all(test_text.count('TEST_F(AxoneArborInterleavedTrainingCheck, ' + name + ')') == 1 for name in NEW_TESTS)
        pattern = r'TEST_F\(AxoneArborInterleavedTrainingCheck,\s*(\w+)\)'
        base_ids = re.findall(pattern, git(CACHE, 'show', ROOT_BASE + ':' + TEST).decode())
        current_ids = re.findall(pattern, test_text)
        assert len(base_ids) == len(set(base_ids)) == 22
        assert len(current_ids) == len(set(current_ids)) == 26
        assert set(current_ids) - set(base_ids) == set(NEW_TESTS) and set(base_ids) <= set(current_ids)
        assert protocol['expected_interleaved_fixture_count'] == len(current_ids)
        assert '#include "../Support/AxoneArborInterleavedTrainingChecks.inc"' in (source / UNIT).read_text()
        helper = load_module('startup305_retained_syntax', source / HELPER)
        helper.REVIEW = REVIEW
        parser = load_module('startup305_argv', SDK / 'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSyntaxPreflight.py')
        assert memory()['available_physical_bytes'] >= 8 * 1024**3 and shutil.disk_usage(D).free >= 64 * 1024**3
        cache = BUILD / 'CMakeCache.txt'
        assert 0 < cache.stat().st_size <= 1024**2
        cache_before, ninja_before = record(cache), record(BUILD / 'build.ninja')
        programs = [line.split('=', 1)[1] for line in cache.read_text().splitlines() if line.startswith('CMAKE_MAKE_PROGRAM:')]
        assert len(programs) == 1
        ninja = Path(programs[0])
        assert os.path.samefile(ninja, Path(r'C:\Qt\Tools\Ninja\ninja.exe'))
        printed = subprocess.run([str(ninja), '-C', str(BUILD), '-t', 'commands', 'Test_PulseLib_StorageComponents'],
                                 capture_output=True, creationflags=0x08000000)
        assert printed.returncode == 0 and 0 < len(printed.stdout) <= 32 * 1024**2
        (REVIEW / 'retained-ninja-commands.txt').write_bytes(printed.stdout)
        contexts = []
        for workspace in ('Libraries/Nmsdk-PulseLib/' + CPP, UNIT):
            matches = []
            for line in printed.stdout.decode('utf-8-sig').splitlines():
                if Path(workspace).name not in line:
                    continue
                args = parser.argv(line)
                indexes = [i for i, arg in enumerate(args) if arg.replace('\\', '/').endswith('/' + workspace)]
                if not indexes:
                    continue
                assert len(indexes) == 1
                if workspace.startswith('Libraries/'):
                    args[indexes[0]] = str(source / workspace)
                    args.append('/I' + str(SDK / 'Libraries/Nmsdk-PulseLib/Core/TimeLearner'))
                    line = subprocess.list2cmdline(args)
                matches.append(dict(workspace_path=workspace, command=line))
            assert len(matches) == 1
            context = dict(source_root=str(SDK), commands=matches)
            contexts.append(context)
        state.update(source_root=root, pulse_source_commit=PULSE_NEW, bin_commit=own['bin_commit'],
                     source_records=records, new_native_tests=list(NEW_TESTS), interleaved_fixture_count=len(current_ids),
                     retained_interleaved_fixture_count=len(base_ids),
                     unchanged_production_headers=True, phase='actual_two_translation_unit_syntax',
                     retained_build=dict(cache=cache_before, build_ninja=ninja_before,
                                         printed_commands=record(REVIEW / 'retained-ninja-commands.txt')))
        save(REVIEW / 'verification.json', state)
        for workspace, context in zip(('Libraries/Nmsdk-PulseLib/' + CPP, UNIT), contexts):
            state['syntax'].append(helper.syntax(source, workspace, context, parser))
            save(REVIEW / 'verification.json', state)
        assert record(cache) == cache_before and record(BUILD / 'build.ninja') == ninja_before
        assert all(record(source / row['workspace_path']) == {k: row[k] for k in ('bytes', 'sha256')} for row in records)
        assert before == {name: source_closure(SDK.parent / name) for name in before}
        state.update(complete=True, actual_translation_units_syntax_checked=2, all_five_sdks_unchanged=True,
                     phase='source_and_syntax_only_native_still_required')
        # Retain exact successful compiler outputs even if a compiler auxiliary
        # fails to close naturally; do not repeat compilation for owner metadata.
        api = _Windows()
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        opening = kernel.OpenJobObjectW
        opening.argtypes, opening.restype = [api.W.DWORD, api.W.BOOL, api.W.LPCWSTR], api.W.HANDLE
        request = small(Path.cwd() / 'request.json')
        handle = opening(4, False, request['job_name'])
        assert handle
        try:
            deadline = time.monotonic() + 180
            while True:
                remaining = [pid for pid in api.pids(handle) if pid != os.getpid()]
                if not remaining or time.monotonic() >= deadline:
                    break
                time.sleep(2)
            state['other_job_members_before_exit'] = remaining
        finally:
            api.close(handle)
    except Exception:
        state['complete'] = False
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(REVIEW / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = small(OWN / 'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_interleaved_startup305_source_owner', finished=False, complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D / 'Reviews/interleaved-startup305-job-03', memory_bytes=3 * 1024**3,
                         maximum_processes=16, maximum_wall_seconds=1800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        proof = small(REVIEW / 'verification.json')
        state['verification'] = dict(path=str(REVIEW / 'verification.json'), **record(REVIEW / 'verification.json'))
        assert job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
        assert job['all_processes_closed'] and not job['descendants_terminated'] and proof['finished'] and proof['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
