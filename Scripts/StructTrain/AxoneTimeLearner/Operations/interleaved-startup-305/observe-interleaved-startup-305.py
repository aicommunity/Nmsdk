"""Query-only held handles for the original syntax job and compiler auxiliaries."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import socket
import sys
import time
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
OUT = C / 'interleaved-startup305-observer-01'
OWNER = C / 'interleaved-startup305-observer-owner-01'
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows, exited_process_times
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def small(path):
    assert 0 < Path(path).stat().st_size <= 1024**2
    return json.loads(Path(path).read_bytes())


def save(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()
    assert len(raw) <= 1024**2
    Path(path).write_bytes(raw)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_interleaved_startup305_query_observer', finished=False, complete=False,
                 models_executed=False, compiler_repeated=False, processes_stopped=False,
                 original_owner_accepted=False, held_processes=[], strict_membership_requeries=0)
    api, job, handles = _Windows(), None, {}
    try:
        production = small(D / 'Reviews/interleaved-startup305-job-03/owned-process.json')
        assert production['pid'] == 16704 and production['creation_filetime'] == '134410921895403660'
        assert production['job_name'] == 'Local\\AxoneWorker-e8e93f1b-bf26-498e-8f98-ba2a66d593d9'
        # The exact expected job name is bound to the retained ready document;
        # the worker identity and membership are rechecked through kernel handles.
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        opening = kernel.OpenJobObjectW
        opening.argtypes, opening.restype = [api.W.DWORD, api.W.BOOL, api.W.LPCWSTR], api.W.HANDLE
        process_open = kernel.OpenProcess
        process_open.argtypes, process_open.restype = [api.W.DWORD, api.W.BOOL, api.W.DWORD], api.W.HANDLE
        job = opening(4, False, production['job_name'])
        assert job
        deadline = time.monotonic() + 600
        while True:
            try:
                members = api.pids(job)
            except RuntimeError as error:
                if 'incomplete_windows_job_membership' not in str(error):
                    raise
                state['strict_membership_requeries'] += 1
                assert state['strict_membership_requeries'] <= 100
                time.sleep(.05)
                continue
            for pid in members:
                if any(key[0] == pid for key in handles):
                    continue
                handle = process_open(0x101000, False, pid)
                if not handle:
                    continue
                keep = False
                try:
                    identity = api.identity(handle)
                    image = Path(identity['executable'])
                    if pid == production['pid']:
                        assert identity['creation_filetime'] == production['creation_filetime']
                        assert os.path.samefile(image, production['executable'])
                    elif image.name.lower() not in ('vctip.exe', 'mspdbsrv.exe', 'conhost.exe'):
                        continue
                    else:
                        allowed = Path(r'C:\Windows\System32\conhost.exe') if image.name.lower() == 'conhost.exe' else (
                            Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64') / image.name)
                        assert os.path.samefile(image, allowed)
                    belongs = api.W.BOOL()
                    api.check(api.in_job(handle, job, ctypes.byref(belongs)))
                    assert belongs.value
                    key = (pid, identity['creation_filetime'])
                    handles[key], keep = handle, True
                    state['held_processes'].append(dict(pid=pid, **identity, job_membership_verified=True,
                                                        image_sha256=hashlib.sha256(image.read_bytes()).hexdigest()))
                    save(OUT / 'verification.json', state)
                finally:
                    if not keep:
                        api.close(handle)
            if not members:
                break
            assert time.monotonic() < deadline
            time.sleep(.5)
        assert any(row['pid'] == production['pid'] for row in state['held_processes'])
        for row in state['held_processes']:
            handle = handles[(row['pid'], row['creation_filetime'])]
            assert not api.running(handle)
            row['same_handle_exit_times'] = exited_process_times(api, handle)
            assert row['same_handle_exit_times']['creation_filetime'] == row['creation_filetime']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    finally:
        for handle in handles.values():
            api.close(handle)
        if job:
            api.close(job)
    state['finished'] = True
    save(OUT / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_interleaved_startup305_observer_owner', finished=False, complete=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D / 'Reviews/interleaved-startup305-observer-job-01',
                         memory_bytes=1024**3, maximum_processes=8, maximum_wall_seconds=900) as owned:
            job = owned.wait()
        state['owned_job'] = job
        assert job['execution'] == 'completed' and job['returncode'] == 0 and job['all_processes_closed']
        assert not job['descendants_terminated'] and small(OUT / 'verification.json')['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
