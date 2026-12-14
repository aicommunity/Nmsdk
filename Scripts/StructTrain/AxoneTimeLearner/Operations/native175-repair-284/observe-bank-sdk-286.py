"""Read-only companion for the ORIGINAL live bank SDK build, with strict re-queries."""
import ast
import ctypes
import hashlib
import json
import os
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
OWN = C / 'bank-sdk286-observer-source-01'
OWNER = C / 'bank-sdk286-observer-owner-01'
OUT = C / 'bank-sdk286-query-observer-01'
BUILD = D / 'Reviews/bank-sdk286-build-01'
OLD = C / 'bank-sdk286-owner-01/auxiliary-observer.json'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows, exited_process_times
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def small(path):
    for attempt in range(50):
        try:
            size = Path(path).stat().st_size
            assert size <= 1024**2
            if size == 0 and attempt < 49:
                time.sleep(.02)
                continue
            assert size > 0
            return json.loads(Path(path).read_bytes())
        except (json.JSONDecodeError, FileNotFoundError):
            if attempt == 49:
                raise
            time.sleep(.02)


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2) + '\n').encode()
    assert len(raw) <= 1024**2
    path.write_bytes(raw)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_bank_sdk286_companion_query_observer', finished=False, complete=False,
                 models_executed=False, compiler_repeated=False, build_restarted=False,
                 build_limits_changed=False, processes_stopped=False, strict_membership_requeries=0,
                 original_observer_accepted=False, auxiliaries=[])
    api, job, main, handles = _Windows(), None, None, {}

    def snapshot():
        for attempt in range(100):
            try:
                return api.pids(job)
            except Exception as error:
                if str(error) != 'incomplete_windows_job_membership' or attempt == 99:
                    raise
                state['strict_membership_requeries'] += 1
                time.sleep(.02)
        raise AssertionError('unreachable')

    try:
        manifest = small(OWN / 'source.json')
        assert record(__file__) == manifest['entry_record']
        pack = C / manifest['pack']['name']
        assert record(pack) == {k: manifest['pack'][k] for k in ('bytes', 'sha256')}
        with pack.open('rb') as stream:
            result = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'],
                                    stdin=stream, capture_output=True, creationflags=0x08000000)
        assert result.returncode == 0
        raw = subprocess.check_output([str(GIT), '-C', str(CACHE), 'show',
                                       manifest['producer_root'] + ':' + manifest['workspace_path']], creationflags=0x08000000)
        assert raw == Path(__file__).read_bytes()
        ast.parse(raw)
        previous = small(OLD)
        assert previous['finished'] and not previous['complete'] and 'incomplete_windows_job_membership' in previous['error']
        state['original_observer'] = dict(path=str(OLD), **record(OLD), earlier_records=len(previous['auxiliaries']))
        owned, request = small(BUILD / 'owned-process.json'), small(BUILD / 'request.json')
        assert owned['pid'] == 6124 and owned['job_name'] == request['job_name']
        assert request['memory_bytes'] == 8 * 1024**3 and request['maximum_processes'] == 64 and request['maximum_wall_seconds'] == 21600
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        opening = kernel.OpenJobObjectW
        opening.argtypes, opening.restype = [api.W.DWORD, api.W.BOOL, api.W.LPCWSTR], api.W.HANDLE
        process_open = kernel.OpenProcess
        process_open.argtypes, process_open.restype = [api.W.DWORD, api.W.BOOL, api.W.DWORD], api.W.HANDLE
        job = opening(4, False, owned['job_name'])
        main = process_open(0x101000, False, owned['pid'])
        assert job and main and api.running(main)
        assert api.identity(main)['creation_filetime'] == owned['creation_filetime']
        belongs = api.W.BOOL()
        api.check(api.in_job(main, job, ctypes.byref(belongs)))
        assert belongs.value
        state['observed_build_main'] = owned
        toolset = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin')
        images = [Path(r'C:\Windows\System32\conhost.exe')] + [p for name in ('vctip.exe', 'mspdbsrv.exe') for p in toolset.rglob(name)]
        deadline = time.monotonic() + 7 * 3600
        while True:
            for pid in snapshot():
                handle = process_open(0x101000, False, pid)
                if not handle:
                    continue
                keep = False
                try:
                    identity = api.identity(handle)
                    key = (pid, identity['creation_filetime'])
                    image = Path(identity['executable'])
                    if key in handles or not any(os.path.samefile(image, p) for p in images):
                        continue
                    member = api.W.BOOL()
                    api.check(api.in_job(handle, job, ctypes.byref(member)))
                    if not member.value and not api.running(handle):
                        continue
                    assert member.value
                    handles[key], keep = handle, True
                    earlier = [r for r in previous['auxiliaries'] if r['pid'] == pid and r['creation_filetime'] == identity['creation_filetime']]
                    state['auxiliaries'].append(dict(pid=pid, **identity, image_record=record(image),
                        job_membership_verified=True, query_handle_retained=True,
                        same_identity_in_original_partial_observer=bool(earlier)))
                    save(OUT / 'result.json', state)
                except OSError:
                    pass
                finally:
                    if not keep:
                        api.close(handle)
            if (BUILD / 'result.json').exists():
                result = small(BUILD / 'result.json')
                assert result['all_processes_closed'] and not snapshot() and not api.running(main)
                state['main_same_handle_exit_times'] = exited_process_times(api, main)
                assert state['main_same_handle_exit_times'] == result['process_times']
                for row in state['auxiliaries']:
                    handle = handles[(row['pid'], row['creation_filetime'])]
                    assert not api.running(handle)
                    row['same_handle_exit_times'] = exited_process_times(api, handle)
                    assert row['same_handle_exit_times']['creation_filetime'] == row['creation_filetime']
                    assert record(row['executable']) == row['image_record']
                state['original_build_job'] = result
                state['final_residual_witnesses'] = [r for r in state['auxiliaries'] if r['pid'] in result['descendants_at_main_exit']
                    and int(r['same_handle_exit_times']['exit_filetime']) >= int(result['process_times']['exit_filetime'])]
                assert set(result['descendants_at_main_exit']) <= {r['pid'] for r in state['final_residual_witnesses']}
                assert record(OLD) == {k: state['original_observer'][k] for k in ('bytes', 'sha256')}
                state['complete'] = True
                break
            assert time.monotonic() < deadline
            time.sleep(.5)
    except Exception:
        state['error'] = traceback.format_exc()
    finally:
        for handle in handles.values():
            api.close(handle)
        if main:
            api.close(main)
        if job:
            api.close(job)
        state['finished'] = True
        save(OUT / 'result.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    manifest = small(OWN / 'source.json')
    assert record(__file__) == manifest['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_bank_sdk286_companion_owner', finished=False, complete=False, models_executed=False)
    save(OWNER / 'initial.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D / 'Reviews/bank-sdk286-query-observer-job-01', memory_bytes=512 * 1024**2,
                         maximum_processes=8, maximum_wall_seconds=7 * 3600 + 300) as owned:
            result = owned.wait()
        state['owned_job'] = result
        proof = small(OUT / 'result.json')
        assert result['execution'] == 'completed' and result['validity'] == 'valid' and result['returncode'] == 0
        assert result['all_processes_closed'] and not result['descendants_terminated'] and proof['complete']
        state['verification'] = dict(path=str(OUT / 'result.json'), **record(OUT / 'result.json'))
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
