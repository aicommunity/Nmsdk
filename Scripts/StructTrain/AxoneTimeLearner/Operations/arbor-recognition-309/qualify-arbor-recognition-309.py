"""Compile the joint native observer and its real test unit with MSVC /Zs only."""
import ast
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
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
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e')
BUILD = Path(r'C:\Projects\nmsdk-axone-builds\d23db61e-axone-startup-release-01')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C/'arbor-recognition309-source-02'
OWNER = C/'arbor-recognition309-owner-02'
OUT = D/'Reviews/arbor-recognition309-source-02'
BASE_ROOT = 'd23db61ea8a51d341b88c1be1fb756560437b141'
BASE_PULSE = '20ba64b25c398c3c7c57d77d3eebcd8b6073463e'
PULSE = '7b6f3e48f74b2a31f08a3163866ec966764ced57'
PROTO = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-arbor-recognition-capture-source-v2.json'
CORE = 'Libraries/Nmsdk-PulseLib/Core/'
UNIT = 'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'
INC = 'Tests/Integration/Support/AxoneArborRecognitionCaptureChecks.inc'
NEW = ('TimeLearner/AxoneArborRecognitionCapture.h', 'TimeLearner/AxoneArborRecognitionCapture.cpp')
HELPER = 'Scripts/StructTrain/AxoneTimeLearner/Operations/native175-repair-284/qualify-bank-feedback-285.py'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent)+os.pathsep+os.environ.get('PATH', '')
os.environ['GIT_NO_LAZY_FETCH'] = '1'
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path = Path(path);assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as f:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(f, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+'\n').encode();assert len(raw) <= 1024**2
    Path(path).write_bytes(raw)


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                                   '-C', str(repo), *args], creationflags=0x08000000)


def tree(repo, commit, prefix):
    rows = {}
    for row in git(repo, 'ls-tree', '-r', '-z', commit, '--', prefix).split(b'\0'):
        if row:
            meta, name = row.split(b'\t', 1);mode, kind, oid = meta.decode().split()
            assert mode in ('100644', '100755') and kind == 'blob';rows[name.decode()] = oid
    return rows


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path);value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value;spec.loader.exec_module(value);return value


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def wait_compiler_auxiliaries(state):
    """Never wait for this worker's own conhost; it exits with this process."""
    api = _Windows();kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    opening = kernel.OpenJobObjectW;opening.argtypes = [api.W.DWORD, api.W.BOOL, api.W.LPCWSTR];opening.restype = api.W.HANDLE
    process_open = kernel.OpenProcess;process_open.argtypes = [api.W.DWORD, api.W.BOOL, api.W.DWORD];process_open.restype = api.W.HANDLE
    job = opening(4, False, read(Path.cwd()/'request.json')['job_name']);assert job
    held = [];state['auxiliaries'] = [];state['membership_requeries'] = 0
    try:
        for retry in range(100):
            try:members = api.pids(job);break
            except RuntimeError as error:
                assert 'incomplete_windows_job_membership' in str(error)
                state['membership_requeries'] += 1;time.sleep(.05)
        else:raise RuntimeError('strict_job_membership_unresolved')
        for pid in members:
            if pid == os.getpid():continue
            handle = process_open(0x101000, False, pid)
            if not handle:continue
            try:
                identity = api.identity(handle);name = Path(identity['executable']).name.lower()
                assert name in ('conhost.exe', 'vctip.exe', 'mspdbsrv.exe'), 'unexpected_residual_child'
                belongs = api.W.BOOL();api.check(api.in_job(handle, job, ctypes.byref(belongs)));assert belongs.value
                row = dict(pid=pid, **identity, job_membership_verified=True, wait_for_exit=name!='conhost.exe')
                state['auxiliaries'].append(row)
                if name!='conhost.exe':held.append((handle, row));handle = None
            finally:
                if handle:api.close(handle)
        save(OUT/'verification.json', state)
        deadline = time.monotonic()+1800
        while any(api.running(handle) for handle, _ in held):
            assert time.monotonic() < deadline, 'compiler_auxiliary_natural_exit_deadline';time.sleep(2)
        from Scripts.StructTrain.TimeLearner.windows_process import exited_process_times
        for handle, row in held:
            row['same_handle_exit_times'] = exited_process_times(api, handle)
            assert row['same_handle_exit_times']['creation_filetime'] == row['creation_filetime']
    finally:
        for handle, _ in held:api.close(handle)
        api.close(job)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_arbor_recognition309_source_and_syntax', finished=False, complete=False, syntax=[],
                 models_executed=False, native_tests_executed=False, runtime_linked=False, object_files_emitted=False,
                 independent_Cal_Test_performed=False, original_Native_repeated=False, full_P8_accepted=False)
    try:
        own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
        for package in own['packs']:
            path = C/package['name'];assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
            with path.open('rb') as f:
                done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                                      stdin=f, capture_output=True, creationflags=0x08000000)
            assert done.returncode == 0
        root = own['root_commit'];assert git(CACHE, 'show', root+':'+own['workspace_path']) == Path(__file__).read_bytes()
        ast.parse(Path(__file__).read_bytes())
        assert git(CACHE, 'rev-parse', root+':Libraries/Nmsdk-PulseLib').decode().strip() == PULSE
        assert git(CACHE, 'rev-parse', root+':Rdk') == git(CACHE, 'rev-parse', BASE_ROOT+':Rdk')
        before = {name: source_closure(SDK.parent/name) for name in
                  ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e','b80d969b','d23db61e')}
        tests, old_tests = tree(CACHE, root, 'Tests/Integration'), tree(CACHE, BASE_ROOT, 'Tests/Integration')
        assert {k for k in set(tests)|set(old_tests) if tests.get(k)!=old_tests.get(k)} == {UNIT, INC}
        pulse_repo = CACHE/'Libraries/Nmsdk-PulseLib'
        core, old_core = tree(pulse_repo, PULSE, 'Core'), tree(pulse_repo, BASE_PULSE, 'Core')
        assert {k for k in set(core)|set(old_core) if core.get(k)!=old_core.get(k)} == {'Core/'+name for name in NEW}
        assert len(tests)+len(core) == 618 and all(core[name]==oid for name,oid in old_core.items())
        source = OUT/'source';records = []
        contents = [(name, git(CACHE, 'cat-file', 'blob', oid)) for name,oid in tests.items()]
        contents += [('Libraries/Nmsdk-PulseLib/Core/'+name, git(pulse_repo, 'show', PULSE+':Core/'+name)) for name in NEW]
        contents += [(HELPER, git(CACHE, 'show', root+':'+HELPER))]
        for name, raw in contents:
            path = source/name;path.parent.mkdir(parents=True, exist_ok=True);path.write_bytes(raw)
            records.append(dict(workspace_path=name, **record(path)))
        raw = git(CACHE/'Bin', 'show', own['bin_commit']+':'+PROTO);protocol = json.loads(raw)
        assert not protocol['runtime_execution_allowed'] and protocol['new_pulse_source']==PULSE
        assert protocol['CPP_namespace_files']==618 and protocol['requested_native_fixture_count']==34
        assert protocol['queued_native_zone_identity_required'] is True
        names = re.findall(r'TEST_F\(AxoneArborRecognitionCaptureCheck,\s*(\w+)\)', (source/INC).read_text())
        assert names==protocol['fixed_M2_fixture_names'] and len(names)==len(set(names))==24
        assert (source/INC).read_text().count('TEST_P(AxoneArborRecognitionM4Check,')==1
        assert '#include "../Support/AxoneArborRecognitionCaptureChecks.inc"' in (source/UNIT).read_text()
        for span in (25,50,100,200,480):
            for mode in ('ns','rs'):
                name = protocol['source_profile']['M4_condition_prefix'][4:]+f'span{span}_{mode}_r2_relative.json'
                assert git(CACHE/'Bin', 'show', own['bin_commit']+':'+name) == (SDK/'Bin'/name).read_bytes().replace(b'\r\n', b'\n')
        path = source/'Bin'/PROTO;path.parent.mkdir(parents=True, exist_ok=True);path.write_bytes(raw)
        records.append(dict(workspace_path='Bin/'+PROTO, **record(path)))
        assert memory()['available_physical_bytes']>=8*1024**3 and shutil.disk_usage(D).free>=64*1024**3
        cache, ninja_file = BUILD/'CMakeCache.txt', BUILD/'build.ninja'
        cache_before, ninja_before = record(cache), record(ninja_file)
        programs = [line.split('=',1)[1] for line in cache.read_text().splitlines() if line.startswith('CMAKE_MAKE_PROGRAM:')]
        assert len(programs)==1 and os.path.samefile(programs[0], r'C:\Qt\Tools\Ninja\ninja.exe')
        done = subprocess.run([programs[0], '-C', str(BUILD), '-t', 'commands', 'Test_PulseLib_StorageComponents'], capture_output=True, creationflags=0x08000000)
        assert done.returncode==0 and 0<len(done.stdout)<=32*1024**2
        parser = module('arbor309_argv', SDK/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15ArborSyntaxPreflight.py')
        helper = module('arbor309_retained_syntax', source/HELPER);helper.SDK=SDK;helper.REVIEW=OUT
        state.update(producer_root=root, pulse_source=PULSE, bin_commit=own['bin_commit'], source_records=records,
                     CPP_namespace_files=618, native_fixture_count=34, linked_or_executed_native_fixture_count=0,
                     retained_cache=cache_before, retained_build_ninja=ninja_before, phase='actual_two_unit_syntax')
        save(OUT/'verification.json', state)
        for target, template in ((CORE+NEW[1], CORE+'TimeLearner/AxoneRecognitionCapture.cpp'), (UNIT, UNIT)):
            commands = []
            for line in done.stdout.decode('utf-8-sig').splitlines():
                if Path(template).name not in line:continue
                args = parser.argv(line);indices = [i for i,a in enumerate(args) if a.replace('\\','/').endswith('/'+template)]
                if not indices:continue
                assert len(indices)==1;args[indices[0]]=str(source/target)
                args.extend(['/I'+str(source/'Libraries/Nmsdk-PulseLib/Core'), '/I'+str(SDK/'Libraries/Nmsdk-PulseLib/Core/TimeLearner')])
                commands.append(dict(workspace_path=target, command=subprocess.list2cmdline(args)))
            assert len(commands)==1
            state['syntax'].append(helper.syntax(source, target, dict(source_root=str(SDK), commands=commands), parser))
            save(OUT/'verification.json', state)
        assert record(cache)==cache_before and record(ninja_file)==ninja_before
        assert all(record(source/r['workspace_path'])=={k:r[k] for k in ('bytes','sha256')} for r in records)
        assert before=={name:source_closure(SDK.parent/name) for name in before}
        state.update(complete=True, actual_Msvc_Zs_units=2, all_seven_sdks_unchanged=True, phase='source_and_syntax_only_native_still_required')
        wait_compiler_auxiliaries(state)
    except Exception:
        state['complete']=False;state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_arbor_recognition309_source_owner', finished=False, complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D/'Reviews/arbor-recognition309-job-02', memory_bytes=3*1024**3,
                         maximum_processes=16, maximum_wall_seconds=2400) as owned:
            job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
