"""Validate declared controls and compile both changed units with MSVC /Zs."""
import ast
import ctypes
import hashlib
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import traceback
from pathlib import Path

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'bank-feedback285-source-03'
OWNER = C / 'bank-feedback285-owner-03'
REVIEW = D / 'Reviews/bank-feedback285-source-03'
BUILD = Path(r'C:\Projects\nmsdk-axone-builds\2d04abb4-axone-shared-release-01')
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

PREFIX = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/bank-feedback-control-v1/'
CHANGED = {
    'Tests/Integration/Support/AxoneArborTrainingCohortChecks.inc',
    'Tests/Integration/Support/AxoneBankFeedbackControl.h',
    'Tests/Integration/Support/AxonePrivateMutationManagedChecks.inc',
    'Tests/Integration/Support/AxonePrivatePeerContinuationChecks.inc',
    'Tests/Integration/Support/AxoneArborInterleavedTrainingChecks.inc',
    'Tests/Integration/Libraries/Test_PulseLib_AxoneManagedTraining.cpp',
    'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp',
}


def small(path):
    assert 0 < Path(path).stat().st_size <= 1024**2
    return json.loads(Path(path).read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2) + '\n').encode()
    assert len(raw) <= 1024**2
    path.write_bytes(raw)


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                                    '-C', str(repo), *args], creationflags=0x08000000)


def tree(repo, commit, prefix):
    result = {}
    for row in git(repo, 'ls-tree', '-r', '-z', commit, '--', prefix).split(b'\0'):
        if not row:
            continue
        meta, name = row.split(b'\t', 1)
        mode, kind, oid = meta.decode().split()
        assert mode in ('100644', '100755') and kind == 'blob'
        result[name.decode()] = oid
    return result


def syntax(source, name, context, parser):
    old = Path(context['source_root'])
    rows = [r for r in context['commands'] if r['workspace_path'] == name]
    assert len(rows) == 1
    original = parser.argv(rows[0]['command'])
    compiler = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\cl.exe')
    assert os.path.samefile(original[0], compiler)
    compiler_record = record(compiler)
    adapted, skip = [], False
    for arg in original[1:]:
        if skip:
            skip = False
            continue
        low = arg.lower()
        assert not arg.startswith('@') and not low.startswith(('/yc', '/yu', '/fa', '/fr'))
        if low in ('/fo', '/fd', '/fp'):
            skip = True
            continue
        if low.startswith(('/fo', '/fd', '/fp')) or low in ('/c', '-c', '/fs', '/showincludes'):
            continue
        assert low not in ('/link', '/ld', '/e', '/ep', '/p')
        arg = arg.replace(str(old), str(SDK)).replace(old.as_posix(), SDK.as_posix())
        arg = arg.replace(str(SDK / 'Tests/Integration'), str(source / 'Tests/Integration'))
        arg = arg.replace((SDK / 'Tests/Integration').as_posix(), (source / 'Tests/Integration').as_posix())
        adapted.append(arg)
    assert not skip and any(a in (str(source / name), (source / name).as_posix()) for a in adapted)
    if name.endswith('AxoneNativeProbe.cpp'):
        assert len([a for a in adapted if 'NMSDK_AXONE_CORPUS_ROOT' in a]) == 1
    adapted += ['/I' + str(SDK / 'Tests/Integration/Libraries'), '/Zs']
    folder = REVIEW / Path(name).stem
    folder.mkdir(exist_ok=False)
    response = folder / 'syntax.rsp'
    response.write_text(subprocess.list2cmdline(adapted) + '\n')
    vcvars = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvarsall.bat')
    wrapper = folder / 'syntax.cmd'
    wrapper.write_bytes(('@echo off\r\ncall "' + str(vcvars) + '" x64 -vcvars_ver=14.40.33807 >nul\r\n'
                         'if errorlevel 1 exit /b %errorlevel%\r\n"' + str(compiler) + '" @"' + str(response) +
                         '"\r\nexit /b %errorlevel%\r\n').encode())
    with (folder / 'stdout.log').open('xb') as stdout, (folder / 'stderr.log').open('xb') as stderr:
        done = subprocess.run([os.environ['COMSPEC'], '/d', '/c', str(wrapper)], cwd=folder,
                              stdout=stdout, stderr=stderr, creationflags=0x08000000)
    result = dict(workspace_path=name, returncode=done.returncode, source=record(source / name),
                  compiler=dict(path=str(compiler), **compiler_record), arguments=adapted,
                  response=record(response), stdout=record(folder / 'stdout.log'), stderr=record(folder / 'stderr.log'))
    save(folder / 'syntax.json', result)
    assert done.returncode == 0 and record(compiler) == compiler_record
    assert not any(p.suffix.lower() in ('.obj', '.pdb', '.exe') for p in folder.iterdir())
    return result


def worker():
    REVIEW.mkdir(exist_ok=False)
    state = dict(kind='axone_bank_feedback_source_and_actual_syntax', finished=False, complete=False,
                 models_executed=False, native_tests_executed=False, object_files_emitted=False,
                 runtime_linked=False, physical_hypothesis_verified=False, syntax=[])
    try:
        manifest = small(OWN / 'source.json')
        assert record(__file__) == manifest['entry_record']
        for pack in manifest['packs']:
            path = C / pack['name']
            assert record(path) == {k: pack[k] for k in ('bytes', 'sha256')}
            repo = CACHE / 'Bin' if pack['repository'] == 'Bin' else CACHE
            with path.open('rb') as stream:
                result = subprocess.run([str(GIT), '-C', str(repo), 'index-pack', '--stdin'],
                                        stdin=stream, capture_output=True, creationflags=0x08000000)
            assert result.returncode == 0
        root, bin_commit = manifest['root_commit'], manifest['bin_commit']
        assert git(CACHE, 'show', root + ':' + manifest['workspace_path']) == Path(__file__).read_bytes()
        ast.parse(Path(__file__).read_bytes())
        before = source_closure(SDK)
        assert before['root']['head'] == '2d04abb47fb0feca0782f0986bd7c254aa43c8aa'
        assert all(r['status'] == '' and ('recorded_gitlink' not in r or r['head'] == r['recorded_gitlink']) for r in before.values())
        pulse = git(CACHE, 'rev-parse', root + ':Libraries/Nmsdk-PulseLib').decode().strip()
        assert pulse == '67de11685dbbdbf6da35a5507b976c165af7474a'
        assert git(CACHE, 'rev-parse', root + ':Rdk') == git(CACHE, 'rev-parse', before['root']['head'] + ':Rdk')
        old = tree(CACHE, before['root']['head'], 'Tests/Integration')
        current = tree(CACHE, root, 'Tests/Integration')
        assert {k for k in set(old) | set(current) if old.get(k) != current.get(k)} == CHANGED
        assert len(current) + len(tree(CACHE / 'Libraries/Nmsdk-PulseLib', pulse, 'Core')) == 615
        source = REVIEW / 'source'
        source.mkdir()
        files = []
        for name, oid in current.items():
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(git(CACHE, 'cat-file', 'blob', oid))
            files.append(dict(workspace_path=name, **record(path)))
        index_raw = git(CACHE / 'Bin', 'show', bin_commit + ':' + PREFIX + 'index.json')
        index = json.loads(index_raw)
        assert index['count'] == len(index['conditions']) == 12 and index['positive'] == index['negative'] == 6
        assert not index['runtime_execution_allowed'] and not index['full_P8_accepted']
        assert tree(CACHE, index['source_root_commit'], 'Tests/Integration') == current
        ids, factor_cells, configs = set(), set(), []
        for row in index['conditions']:
            raw = git(CACHE / 'Bin', 'show', bin_commit + ':' + PREFIX + row['file'])
            assert len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256'] and b'\r' not in raw
            c = json.loads(raw)
            assert c['condition_id'] == row['condition_id'] and c['native_test_id'] == row['native_test_id']
            assert c['condition_id'] not in ids
            ids.add(c['condition_id'])
            factor_cells.add((c['family'], c['normalization'], c['control']))
            assert c['source']['source_isi_s'] == [.01, .08] and c['source']['whole_packet_on_every_path']
            assert c['source']['frequency_hz'] == 2000 and c['measurement']['end_tick'] == 600
            assert c['measurement']['maximum_delay_ticks'] == 1200 and c['cohort']['managed_maximum_presentations'] == 64
            active = c['control'] == 'active_feedback'
            assert c['actor']['threshold_v'] == (.0035 if active else 1.)
            assert c['measurement']['amplitude_absolute_tolerance_v'] == (1e-8 if active else 0.)
            assert c['measurement']['amplitude_relative_tolerance'] == (1e-4 if active else 0.)
            assert c['expected']['receiving_bank_write_required'] == c['expected']['actual_actor_feedback_required'] == active
            path = source / 'Bin' / PREFIX / row['file']
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            configs.append(dict(workspace_path='Bin/' + PREFIX + row['file'], **record(path)))
        assert factor_cells == {(f, n, c) for f in ('managed', 'peer', 'interleaved')
                                for n in ('SynapseCount', 'TipResistance') for c in ('active_feedback', 'passive_no_write')}
        state.update(source_records=files, config_records=configs, source_root=root, input_bin_commit=bin_commit,
                     cpp_namespace_files=615, conditions_checked=12, phase='actual_two_translation_unit_syntax')
        save(REVIEW / 'verification.json', state)
        spec = importlib.util.spec_from_file_location('bank_feedback_argv', SDK / 'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSyntaxPreflight.py')
        parser = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(parser)
        assert memory()['available_physical_bytes'] >= 8 * 1024**3 and shutil.disk_usage(D).free >= 64 * 1024**3
        cache = BUILD / 'CMakeCache.txt'
        assert 0 < cache.stat().st_size <= 1024**2
        cache_before, ninja_file_before = record(cache), record(BUILD / 'build.ninja')
        programs = [line.split('=', 1)[1] for line in cache.read_text().splitlines()
                    if line.startswith('CMAKE_MAKE_PROGRAM:') and '=' in line]
        assert len(programs) == 1
        ninja = Path(programs[0])
        assert os.path.samefile(ninja, Path(r'C:\Qt\Tools\Ninja\ninja.exe'))
        ninja_before = record(ninja)
        # This Ninja metadata tool prints retained build commands; it builds nothing.
        commands = subprocess.run([str(ninja), '-C', str(BUILD), '-t', 'commands', 'Test_PulseLib_StorageComponents'],
                                  capture_output=True, creationflags=0x08000000)
        assert commands.returncode == 0 and 0 < len(commands.stdout) <= 32 * 1024**2
        (REVIEW / 'retained-ninja-commands.txt').write_bytes(commands.stdout)
        context = dict(source_root=str(SDK), commands=[])
        for line in commands.stdout.decode('utf-8-sig').splitlines():
            if not any(name in line for name in ('Test_PulseLib_AxoneManagedTraining.cpp', 'Test_PulseLib_AxoneNativeProbe.cpp')):
                continue
            args = parser.argv(line)
            for name in ('Test_PulseLib_AxoneManagedTraining.cpp', 'Test_PulseLib_AxoneNativeProbe.cpp'):
                if any(arg.replace('\\', '/').endswith('/' + name) for arg in args):
                    context['commands'].append(dict(workspace_path='Tests/Integration/Libraries/' + name, command=line))
        assert len(context['commands']) == 2
        state['actual_command_context'] = dict(cache=dict(path=str(cache), **cache_before),
            build_ninja=dict(path=str(BUILD / 'build.ninja'), **ninja_file_before),
            ninja=dict(path=str(ninja), **ninja_before), commands=context['commands'],
            printed_commands=record(REVIEW / 'retained-ninja-commands.txt'), metadata_only=True)
        save(REVIEW / 'verification.json', state)
        for name in ('Test_PulseLib_AxoneManagedTraining.cpp', 'Test_PulseLib_AxoneNativeProbe.cpp'):
            state['syntax'].append(syntax(source, 'Tests/Integration/Libraries/' + name, context, parser))
            save(REVIEW / 'verification.json', state)
        assert source_closure(SDK) == before
        assert all(record(source / r['workspace_path']) == {k: r[k] for k in ('bytes', 'sha256')} for r in files + configs)
        assert record(cache) == cache_before and record(BUILD / 'build.ninja') == ninja_file_before
        assert record(ninja) == ninja_before
        # Allow compiler-owned auxiliary processes to leave naturally inside THIS job.
        api = _Windows()
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        opening = kernel.OpenJobObjectW
        opening.argtypes, opening.restype = [api.W.DWORD, api.W.BOOL, api.W.LPCWSTR], api.W.HANDLE
        request = small(Path.cwd() / 'request.json')
        handle = opening(4, False, request['job_name'])
        assert handle
        try:
            deadline = time.monotonic() + 120
            while True:
                remaining = [pid for pid in api.pids(handle) if pid != os.getpid()]
                if not remaining or time.monotonic() >= deadline:
                    break
                time.sleep(2)
            state['other_job_members_before_exit'] = remaining
        finally:
            api.close(handle)
        assert not remaining
        state.update(complete=True, actual_translation_units_syntax_checked=2, SDK_unchanged=True,
                     source_projection_unchanged=True, phase='source_and_syntax_only_native_still_required')
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(REVIEW / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    manifest = small(OWN / 'source.json')
    assert record(__file__) == manifest['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_bank_feedback_source_owner', finished=False, complete=False, models_executed=False)
    save(OWNER / 'initial.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D / 'Reviews/bank-feedback285-job-03', memory_bytes=3 * 1024**3,
                         maximum_processes=16, maximum_wall_seconds=3600) as owned:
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
