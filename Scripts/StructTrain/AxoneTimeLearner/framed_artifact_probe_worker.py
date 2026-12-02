"""One bounded service phase for the Qt artifact codec; no neuron libraries."""
import argparse
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback

QT = Path(r'C:\Qt\5.15.2\msvc2019_64')
VCVARS = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat')


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def record(path):
    return {'path': str(path), 'bytes': path.stat().st_size,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def close_owned_compiler_helpers(source, allow_msvc=True, *, memory_bytes=512*1024**2, maximum_processes=8):
    """Stop only private persistent MSVC helpers after the compiler returned.

    The unchanged outer Job must still finish without any live descendants.
    Other jobs and unknown executables are never selected for this cleanup.
    """
    sys.path.insert(0, str(source))
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    api = _Windows()
    limits = api.limits(None)
    need((memory_bytes, maximum_processes) in ((512*1024**2, 8), (2*1024**3, 32), (2*1024**3, 64), (4*1024**3, 64)) and
         limits['memory_bytes'] == memory_bytes and limits['maximum_processes'] == maximum_processes,
         'framed_probe_compiler_job_limits_changed')
    open_process = C.WinDLL('kernel32', use_last_error=True).OpenProcess
    open_process.argtypes = [api.W.DWORD, api.W.BOOL, api.W.DWORD]
    open_process.restype = api.W.HANDLE
    own = os.getpid()
    members = api.pids(None)
    need(own in members, 'framed_probe_compiler_not_in_owned_job')
    observed, consoles, membership = [], [], [{'phase': 'before_cleanup', 'pids': members}]
    try:
        for pid in members:
            if pid == own:
                continue
            handle = open_process(0x100000|0x1000|0x1, False, pid)
            if not handle:
                need(pid not in api.pids(None), 'framed_probe_compiler_child_unobservable')
                continue
            try:
                if not api.running(handle):
                    continue
                identity = api.identity(handle)
                path = Path(identity['executable'])
                item = {'pid': pid, **identity, 'file': record(path), 'closed': False}
                observed.append(item)
                console = Path(os.environ['SystemRoot'])/'System32/conhost.exe'
                if path == console.resolve(strict=True):
                    # The console host can outlive a just-closed tool briefly.
                    # Retain this exact handle and wait; never terminate it.
                    consoles.append((handle, item))
                    item['action'] = 'wait_for_owned_console_host'
                    handle = None
                    continue
                need(pid in api.pids(None) and path.is_relative_to(VCVARS.parents[3]) and
                     allow_msvc and path.name.lower() in ('vctip.exe', 'mspdbsrv.exe'),
                     'framed_probe_unknown_compiler_descendant')
                need(api.identity(handle) == identity, 'framed_probe_compiler_helper_identity_changed')
                api.check(api.terminate_process(handle, 0))
                need(api.wait(handle, 10000) == 0, 'framed_probe_compiler_helper_not_closed')
                item['closed'] = True
                item['action'] = 'close_private_msvc_helper'
            finally:
                if handle:
                    api.close(handle)
        # A private console host may remain attached to this service worker.
        # Detach only the calling worker; inherited stdout/stderr are files.
        free_console = C.WinDLL('kernel32', use_last_error=True).FreeConsole
        free_console.argtypes = []
        free_console.restype = api.W.BOOL
        console_detached = bool(free_console())
        console_error = 0 if console_detached else C.get_last_error()
        need(console_detached or console_error == 6, 'framed_probe_console_detach_failed')
        for handle, item in consoles:
            need(api.wait(handle, 10000) == 0, 'framed_probe_owned_console_host_not_closed')
            item['closed'] = True
        # A signalled retained handle can briefly remain in Job accounting.
        # Wait only for those exact, already closed helpers. Unknown or still
        # live descendants are refused; they are never killed by this wait.
        deadline = time.monotonic()+2.
        while True:
            remaining = api.pids(None)
            membership.append({'phase': 'after_helper_closure', 'pids': remaining})
            if remaining == [own]:
                break
            closed = {item['pid'] for item in observed if item['closed']}
            need(own in remaining and set(remaining)-{own} <= closed,
                 'framed_probe_unobserved_or_live_descendant_after_cleanup')
            need(time.monotonic() < deadline, 'framed_probe_compiler_descendants_still_live')
            time.sleep(.02)
    finally:
        for handle, _ in consoles:
            api.close(handle)
        with (Path.cwd()/'service-helpers.json').open('x', encoding='utf-8', newline='\n') as stream:
            json.dump({'scope': 'current_bounded_compiler_job_only', 'helpers': observed,
                       'expected_memory_bytes': memory_bytes, 'expected_maximum_processes': maximum_processes,
                       'job_membership': membership,
                       'calling_worker_free_console_succeeded': locals().get('console_detached'),
                       'calling_worker_free_console_error': locals().get('console_error')}, stream, indent=2)
            stream.write('\n')
    return observed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--action', choices=('compile', 'run', 'tests'), required=True)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--artifact-root', type=Path, required=True)
    args = parser.parse_args()
    need(socket.gethostname().upper() == 'AQUA3060', 'framed_probe_server15_required')
    source, artifacts = args.source_root.resolve(strict=True), args.artifact_root.resolve()
    need(source.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')) and
         artifacts.is_relative_to(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews')), 'framed_probe_path_scope')
    result = {'kind': 'axone_framed_artifact_service_phase', 'schema_version': 1,
              'action': args.action, 'complete': False, 'models_executed': False}
    try:
        if args.action == 'compile':
            need(not artifacts.exists(), 'framed_probe_fresh_compiler_outputs')
            artifacts.mkdir(parents=True, exist_ok=False)
            probe = source/'Tests/Integration/Support/AxoneFramedArtifactProbe.cpp'
            command = 'call "'+str(VCVARS)+'" > "'+str(artifacts/'compiler-environment.log')+'" 2>&1 && '
            command += 'where cl.exe > "'+str(artifacts/'compiler-path.txt')+'" && cl.exe /nologo /std:c++20 /EHsc /O2 /MD /DNDEBUG /DQT_CORE_LIB /DQT_NO_DEBUG '
            command += '/I"'+str(QT/'include')+'" /I"'+str(QT/'include/QtCore')+'" "'+str(probe)+'" '
            command += '/Fo"'+str(artifacts/'framed_probe.obj')+'" /Fe"'+str(artifacts/'framed_probe.exe')+'" '
            command += '/link /LIBPATH:"'+str(QT/'lib')+'" Qt5Core.lib kernel32.lib'
            batch = artifacts/'compile.cmd'
            batch.write_text('@echo off\n'+command+'\nexit /b %errorlevel%\n', encoding='utf-8', newline='\r\n')
            with (artifacts/'compile.stdout.log').open('xb') as stdout, (artifacts/'compile.stderr.log').open('xb') as stderr:
                # VsDevCmd otherwise starts an asynchronous telemetry process.
                # Keep this service Job self-contained without changing global settings.
                compiler_environment = dict(os.environ, VSCMD_SKIP_SENDTELEMETRY='1')
                process = subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=artifacts, stdout=stdout,
                                         stderr=stderr, env=compiler_environment, timeout=150,
                                         creationflags=subprocess.CREATE_NO_WINDOW)
            need(process.returncode == 0, 'framed_probe_compilation_failed')
            result['owned_compiler_helper_cleanup'] = close_owned_compiler_helpers(source)
            compiler = Path((artifacts/'compiler-path.txt').read_text(encoding='utf-8-sig').splitlines()[0])
            dependency = [VCVARS, VCVARS.parents[3]/'Common7/Tools/VsDevCmd.bat',
                          compiler, QT/'include/QtCore/qbytearray.h', QT/'include/QtCore/qfile.h',
                          QT/'lib/Qt5Core.lib', QT/'bin/Qt5Core.dll', artifacts/'framed_probe.exe']
            result['dependencies'] = [record(p) for p in dependency]
            compiler_result = {'kind': 'axone_framed_artifact_compiler_dependencies', 'schema_version': 1,
                               'complete': True, 'dependencies': result['dependencies']}
            (artifacts/'compiler-result.json').write_text(json.dumps(compiler_result, indent=2)+'\n', encoding='utf-8')
        else:
            compiler_result = json.loads((artifacts/'compiler-result.json').read_bytes())
            need(all(record(Path(r['path'])) == r for r in compiler_result['dependencies']), 'framed_probe_dependency_changed')
            environment = dict(os.environ, PATH=str(QT/'bin')+';'+os.environ.get('PATH', ''))
            if args.action == 'run':
                output = artifacts/'probe-output'
                output.mkdir(exist_ok=False)
                environment['TIMELEARNER_EXECUTION_OUTPUT'] = str(output)
                process = subprocess.run([str(artifacts/'framed_probe.exe')], cwd=artifacts, env=environment,
                                         capture_output=True, timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
                (artifacts/'probe.stdout.log').write_bytes(process.stdout)
                (artifacts/'probe.stderr.log').write_bytes(process.stderr)
                need(process.returncode == 0, 'framed_probe_runtime_failed')
                probe = json.loads(process.stdout)
                need(probe['checks_passed'] == len(set(probe['checks'])) == 14 and probe['models_executed'] is False and
                     Path(probe['loaded_qt_core']).resolve(strict=True) == (QT/'bin/Qt5Core.dll').resolve(strict=True),
                     'framed_probe_inventory_or_loaded_qt_changed')
                result['cpp_probe'] = probe
            else:
                tests = artifacts/'reader-tests'
                tests.mkdir(exist_ok=False)
                environment.update(AXONE_FRAMED_TEST_ROOT=str(tests), AXONE_FRAMED_CPP_OUTPUT=str(artifacts/'probe-output'))
                process = subprocess.run([sys.executable, '-I', '-S', '-B',
                    str(source/'Scripts/StructTrain/AxoneTimeLearner/test_framed_artifacts.py')], env=environment,
                    capture_output=True, timeout=120, creationflags=subprocess.CREATE_NO_WINDOW)
                (artifacts/'tests.stdout.log').write_bytes(process.stdout)
                (artifacts/'tests.stderr.log').write_bytes(process.stderr)
                need(process.returncode == 0 and b'Ran 17 tests' in process.stderr and b'skipped' not in process.stderr,
                     'framed_probe_reader_tests_failed')
                result['reader_tests_passed'] = 17
            need(all(record(Path(r['path'])) == r for r in compiler_result['dependencies']), 'framed_probe_dependency_changed_after_run')
            result['owned_service_cleanup'] = close_owned_compiler_helpers(source, allow_msvc=False)
        result['complete'] = True
    except Exception:
        result['error'] = traceback.format_exc()
    with (Path.cwd()/'phase-result.json').open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps({k: result.get(k) for k in ('action', 'complete', 'error')}))
    return 0 if result['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
