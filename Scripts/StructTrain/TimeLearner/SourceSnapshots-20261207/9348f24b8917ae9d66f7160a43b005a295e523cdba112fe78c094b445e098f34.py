"""Bounded private existing-build diagnostic; never configure or run native tests."""
from pathlib import Path
import os, sys, subprocess, json, hashlib, ctypes as C, threading, time, traceback, re, msvcrt
from ctypes import wintypes as W
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding='utf-8')
BASE = Path('C:/Projects/TimeLearnerWorker')
SOURCE = BASE/'source-fixture-identity-windows-a2'
BUILD = BASE/'build-fixture-identity-windows-a2'
RUNTIME = BASE/'runtime-fixture-identity-windows-a2'
PRIOR = BASE/'jobs/windows-domain-fixture-identity-a2'
OUT = BASE/'jobs/windows-domain-fixture-noop-a5'
ROOT = '818dd80aa9c0a311ab3fae314449600f7edbc29f'
PULSE = '3accbed3c5d6ac2eaff98970227485a9d899835c'
os.environ['GIT_NO_LAZY_FETCH'] = '1'
OUT.mkdir(exist_ok=False)
sys.path.insert(0, str(SOURCE))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows, execute
from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record, runtime_content_identity, digest_json

def write(name, value):
    path = OUT/name
    assert not path.exists(), ('immutable_output_exists', str(path))
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')

def sha(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''): value.update(block)
    return value.hexdigest()

def inventory(folder):
    return {p.relative_to(folder).as_posix(): {'bytes': p.stat().st_size, 'sha256': sha(p)}
            for p in sorted(folder.rglob('*')) if p.is_file()}

def build_records():
    names = ['CMakeCache.txt', 'build.ninja', '.ninja_log', '.ninja_deps',
             'CMakeFiles/rules.ninja', 'CMakeFiles/VerifyGlobs.cmake', 'CMakeFiles/cmake.verify_globs']
    return {name: {'bytes': (BUILD/name).stat().st_size, 'sha256': sha(BUILD/name)}
            for name in names if (BUILD/name).is_file()}

api = _Windows()
kernel = C.WinDLL('kernel32', use_last_error=True)
openjob = kernel.OpenJobObjectW
openjob.argtypes = (W.DWORD, W.BOOL, W.LPCWSTR); openjob.restype = W.HANDLE
openprocess = kernel.OpenProcess
openprocess.argtypes = (W.DWORD, W.BOOL, W.DWORD); openprocess.restype = W.HANDLE

def job_state(name):
    C.set_last_error(0)
    handle = openjob(4, False, name)
    if handle:
        try: return {'state': 'openable', 'pids': api.pids(handle)}
        finally: api.close(handle)
    error = C.get_last_error()
    assert error == 2, ('OpenJobObjectW_failed', name, error)
    return {'state': 'absent', 'pids': [], 'winerror': error}

def capture_identities(stop, process_out, records, errors):
    """Observe only the new owned Job; never enumerate or stop global processes."""
    observer = _Windows()
    handle = None
    try:
        while not stop.is_set():
            request_path = process_out/'request.json'
            if not handle and request_path.exists():
                try:
                    request = json.loads(request_path.read_text())
                    C.set_last_error(0); handle = openjob(4, False, request['job_name'])
                except (OSError, ValueError, KeyError): pass
            if handle:
                for pid in observer.pids(handle):
                    C.set_last_error(0); process = openprocess(0x1000, False, pid)
                    if not process:
                        error = {'operation': 'OpenProcess', 'pid': pid, 'winerror': C.get_last_error()}
                        if error not in errors: errors.append(error)
                        continue
                    try:
                        record = {'pid': pid, **observer.identity(process)}
                        key = (pid, record['creation_filetime'])
                        if key not in records:
                            record['observed_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
                            records[key] = record
                    except OSError as error:
                        value = {'operation': 'identity', 'pid': pid, 'reason': str(error)}
                        if value not in errors: errors.append(value)
                    finally: observer.close(process)
            stop.wait(.01)
    except BaseException as error:
        errors.append({'operation': 'observer', 'reason': str(error)})
    finally:
        if handle: observer.close(handle)

before = {}; result = None; closure = None; passed = False; observer = None
stop = threading.Event(); identities = {}; identity_errors = []
(OUT/'producer.py').write_bytes(Path(__file__).read_bytes())
write('scope.json', {'attempt_kind': 'bounded_existing_private_build_diagnostic',
      'source_root': str(SOURCE), 'build_root': str(BUILD), 'runtime_root': str(RUNTIME),
      'maximum_wall_seconds': 120, 'native_tests_started': 0, 'configure_flags_changed': False,
      'prior_failed_attempt_reclassified': False, 'scientific_worker_admitted': False})
try:
    for p in (SOURCE, BUILD, RUNTIME):
        assert p.resolve().is_relative_to(BASE.resolve()) and p.is_dir(), str(p)
    old = json.loads((PRIOR/'build-result.json').read_text())
    assert old['returncode'] == 0 and old['execution'] == 'descendants_remaining'
    assert old['all_processes_closed'] is True
    closures = []
    for p in sorted((BASE/'jobs').rglob('result.json')):
        record = json.loads(p.read_text(encoding='utf-8-sig'))
        if record.get('kind') != 'timelearner_windows_process_result': continue
        state = job_state(record['job_name']); assert not state['pids'], (str(p), state)
        if record.get('all_processes_closed') is not True:
            assert record.get('reason') == 'insufficient_windows_available_memory'
            assert record.get('child_resumed') is False and record.get('returncode') is None
            assert state['state'] == 'absent' and not (p.parent/'owned-process.json').exists()
        closures.append({'record': str(p), 'job_name': record['job_name'], **state})
    prior_state = job_state(old['job_name']); assert not prior_state['pids']
    write('prior-owned-closures.json', {'old_a2': prior_state, 'records': closures})
    lockpath = BASE/'locks/worker.lock'
    with lockpath.open('a+b') as lock:
        lock.seek(0); msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        lock.seek(0); msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
    write('lease-preflight.json', {'worker_lock_available': True, 'lock_file': str(lockpath)})
    closure = source_closure(SOURCE)
    assert closure['root'] == {'head': ROOT, 'status': ''}, closure
    assert closure['Libraries/Nmsdk-PulseLib']['head'] == PULSE
    for name, record in closure.items():
        assert record['status'] == ''
        if name != 'root': assert record['head'] == record['recorded_gitlink']
    assert closure == json.loads((PRIOR/'source-closure.json').read_text())
    write('source-before.json', closure)
    cache = (BUILD/'CMakeCache.txt').read_text(encoding='utf-8-sig')
    fields = {line.split(':', 1)[0]: line.split('=', 1)[1] for line in cache.splitlines()
              if ':' in line and '=' in line and not line.startswith('//')}
    assert Path(fields['CMAKE_HOME_DIRECTORY']).resolve() == SOURCE.resolve()
    assert Path(fields['NMSDK_DEPLOY_ROOT']).resolve() == RUNTIME.resolve()
    assert Path(fields['NMSDK_RESOURCE_ROOT']).resolve() == (SOURCE/'Bin').resolve()
    assert fields['CMAKE_BUILD_TYPE'] == 'Release' and fields['CMAKE_GENERATOR'] == 'Ninja'
    commands = json.loads((PRIOR/'commands.json').read_text())
    command = commands['build']
    assert command[1:] == ['--build', str(BUILD), '--target', 'NeuroModelerConsole',
                          'Test_PulseLib_StorageComponents', '--parallel', '1']
    for name in ('runtime-a6', 'runtime-windows-assigned-sdk-a1', RUNTIME.name):
        before[name] = inventory(BASE/name); write(name+'-before.json', before[name])
        if name != RUNTIME.name:
            assert before[name] == json.loads((PRIOR/(name+'-before.json')).read_text())
    write('build-artifacts-before.json', build_records())
    vs = Path('C:/Program Files/Microsoft Visual Studio/18/Community')
    vcvars = vs/'VC/Auxiliary/Build/vcvars64.bat'
    profile = SOURCE/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
    vsdevcmd = vs/'Common7/Tools/VsDevCmd.bat'
    vsrecord = file_record(vsdevcmd)
    assert vsrecord['sha256'] == 'a7815e85d636828e5cf70fe4235b11fcb41750896a4d2d60756b43bacaf4f0b2'
    vslines = vsdevcmd.read_text(encoding='utf-8-sig').splitlines()
    excerpt = [{'line': i+1, 'text': vslines[i]} for i in range(247, 259)]
    assert 'VSCMD_SKIP_SENDTELEMETRY' in vslines[249]
    assert 'START' in vslines[254] and 'powershell.exe' in vslines[254] and 'Send-VsDevShellTelemetry' in vslines[254]
    environment_profile = {
        'kind': 'windows_private_build_environment_profile',
        'only_operational_change_from_a3': False,
        'operational_changes_from_a3': ['owned_cmd VSCMD_SKIP_SENDTELEMETRY=1', 'memory budget 4GiB to 256MiB for warm/no-op diagnostic only'],
        'memory_budget_bytes': 256*1024**2, 'a3_measured_peak_job_memory_bytes': 99479552,
        'budget_rationale': 'bounded warm/no-op diagnostic; not full build or native gates; backend reserve remains 256MiB',
        'environment_delta': {'VSCMD_SKIP_SENDTELEMETRY': {
            'parent_value': os.environ.get('VSCMD_SKIP_SENDTELEMETRY'), 'owned_cmd_value': '1'}},
        'scope': 'SETLOCAL batch assignment before vcvars64; no registry or global settings',
        'installed_vsdevcmd': vsrecord, 'installed_guard_excerpt': excerpt,
        'vcvars64': file_record(vcvars), 'backend_unchanged': True,
        'a3_descendant_causal_identity_established': False}
    write('build-environment-profile.json', environment_profile)
    backend = file_record(SOURCE/'Scripts/StructTrain/TimeLearner/windows_process.py')
    manifest = {'schema_version': 2, 'windows_source_root': str(SOURCE), 'source_closure': closure,
        'executable': file_record(Path(os.environ['COMSPEC'])), 'app_ini': file_record(profile/'vcpkg.json'),
        'compiler': file_record(Path(fields['CMAKE_CXX_COMPILER'])),
        'resolved_libraries': [file_record(p) for p in sorted(RUNTIME.glob('*.dll'))],
        'loaded_process_files': None, 'windows_backend': backend,
        'build_flags': {'role': 'windows_existing_private_build_diagnostic',
                        'windows_backend_sha256': backend['sha256'], 'parallelism': 1, 'ASan': False,
                        'build_environment_profile': environment_profile},
        'loader_environment': {k: os.environ.get(k) for k in ('PATH', 'QT_PLUGIN_PATH', 'QT_QPA_PLATFORM')}}
    manifest['runtime_identity'] = runtime_content_identity(manifest)
    manifest['runtime_fingerprint'] = digest_json(manifest['runtime_identity'])
    write('build-runtime.json', manifest)
    batch = OUT/'build.cmd'
    lines = ['@echo off', 'setlocal', 'set "VSCMD_SKIP_SENDTELEMETRY=1"',
        'call '+subprocess.list2cmdline([str(vcvars)])+' > '+subprocess.list2cmdline([str(OUT/'vcvars.log')])+' 2>&1',
        'if errorlevel 1 exit /b 11', 'set VCPKG_ROOT=C:\\vcpkg', 'set VCPKG_MAX_CONCURRENCY=1',
        'set CMAKE_BUILD_PARALLEL_LEVEL=1', 'set VCPKG_DOWNLOADS='+str(BASE/'downloads'),
        subprocess.list2cmdline(command), 'if errorlevel 1 exit /b 13', 'exit /b 0']
    batch.write_text('\r\n'.join(lines)+'\r\n', encoding='ascii')
    write('commands.json', {'build': command, 'configure': None, 'maximum_wall_seconds': 120})
    process_out = OUT/'build-process'
    observer = threading.Thread(target=capture_identities,
                                args=(stop, process_out, identities, identity_errors), daemon=True)
    observer.start()
    result = execute(manifest, ['/d', '/c', str(batch)], BASE, process_out,
        memory_bytes=256*1024**2, maximum_processes=32, maximum_wall_seconds=120, lock_file=lockpath)
    write('build-result.json', result)
    assert result['execution'] == 'completed' and result['validity'] == 'valid' and result['returncode'] == 0, result
    assert result['all_processes_closed'] is True and not result.get('descendants_at_main_exit')
    assert not job_state(result['job_name'])['pids']
    assert source_closure(SOURCE) == closure
    passed = True
except BaseException as error:
    write('exception.json', {'reason': str(error), 'traceback': traceback.format_exc()})
finally:
    stop.set()
    if observer: observer.join(10)
    for record in identities.values():
        try: record['executable_file'] = file_record(Path(record['executable']))
        except OSError as error: record['executable_file_error'] = str(error)
    write('owned-process-identities.json', {'identities': list(identities.values()), 'errors': identity_errors,
          'observation_scope': 'discrete owned Job process snapshots; not complete spawn history'})
    unchanged = {}
    for name, records in before.items():
        after = inventory(BASE/name); write(name+'-after.json', after); unchanged[name] = after == records
    write('build-artifacts-after.json', build_records())
    source_after = source_closure(SOURCE); write('source-after.json', source_after)
    text = ((OUT/'build-process/stdout.log').read_text(encoding='utf-8', errors='replace')
            if (OUT/'build-process/stdout.log').exists() else '')
    compile_or_link = bool(re.search(r'Building (?:C|CXX) object|Linking (?:CXX|C)|\bcl\.exe\b|\blink\.exe\b', text))
    passed = passed and all(unchanged.values()) and source_after == closure
    write('terminal.json', {'passed': passed, 'attempt_kind': 'bounded_existing_build_diagnostic',
          'build_execution_accepted': bool(result and result['execution'] == 'completed' and result['returncode'] == 0),
          'execution': result.get('execution') if result else 'not_started',
          'compile_or_link_observed': compile_or_link, 'runtime_inventories_unchanged': unchanged,
          'no_op_established': passed and not compile_or_link, 'native_tests_started': 0,
          'scientific_worker_admitted': False, 'prior_failed_attempt_reclassified': False,
          'whole_plan_complete': False, 'scientific_verdict': None})
    print('FINISHED', passed, flush=True)
raise SystemExit(0 if passed else 1)
