from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, time, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
base = Path('D:/Projects/TimeLearnerWorker')
actor = base / 'source-background-git-fr719'
sdk = base / 'source-structured-types-win8-fr581'
sys.path.insert(0, str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure, runtime_content_identity, digest_json
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_process import execute
import Scripts.StructTrain.TimeLearner.windows_process as backend
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
out = base / 'jobs/private-vcpkg-dependencies-fr856'
out.mkdir()
log = (out / 'worker.log').open('x', encoding='utf-8', buffering=1)
sys.stdout = log
sys.stderr = log

def load(p):
    return json.loads(p.read_bytes())

def write(p, z):
    p.write_bytes((json.dumps(z, indent=2, allow_nan=False) + '\n').encode())

def git(p, *args):
    return subprocess.check_output(['git', '-C', str(p), *args], creationflags=subprocess.CREATE_NO_WINDOW)
try:
    old = base / 'jobs/private-vcpkg-dependencies-fr823'
    old_result = load(old / 'process-result.json')
    assert old_result['execution'] == 'process_error' and old_result['all_processes_closed']
    assert load(old / 'failure.json')
    api, k = _kernel()
    write(out / 'owner.json', dict(pid=os.getpid(), **api.identity(k.GetCurrentProcess())))
    before = _source_snapshot(actor, 'd8415831ee80e8ef557bd3de8c4c77121fc6db0e')
    closure = source_closure(sdk)
    write(out / 'source-before.json', before)
    write(out / 'SDK-before.json', closure)
    vcpkg = Path('C:/vcpkg')
    head = git(vcpkg, 'rev-parse', 'HEAD').decode().strip()
    assert head == '5cad485d1ddb649c8fa1022bf0b3908555e6e6ba'
    status = git(vcpkg, 'status', '--porcelain', '--untracked-files=no')
    assert not status
    for name, record in q['profile'].items():
        assert file_record(c / 'profile' / name)['sha256'] == record['sha256']
    vs = Path('C:/Program Files/Microsoft Visual Studio/2022/Community')
    cl = vs / 'VC/Tools/MSVC/14.44.35207/bin/Hostx64/x64/cl.exe'
    toolpaths = [vcpkg / 'vcpkg.exe', cl, vs / 'VC/Auxiliary/Build/vcvars64.bat', vs / 'Common7/Tools/VsDevCmd.bat']
    tools = {str(p): file_record(p) for p in toolpaths}
    write(out / 'tools-before.json', tools)
    deps = Path('D:/tl/deps-fr856')
    deps.mkdir(parents=True)
    assert shutil.disk_usage(deps).free > 128 * 1024 ** 3
    paths = {name: deps / name for name in ['installed', 'buildtrees', 'packages', 'downloads', 'binary-cache']}
    for p in paths.values():
        p.mkdir()
    cmd = [str(vcpkg / 'vcpkg.exe'), 'install', '--triplet=x64-windows-tl', '--host-triplet=x64-windows-tl', '--overlay-triplets=' + str(c / 'profile/triplets'), '--x-install-root=' + str(paths['installed']), '--x-buildtrees-root=' + str(paths['buildtrees']), '--x-packages-root=' + str(paths['packages']), '--binarysource=clear;files,D:/Projects/TimeLearnerWorker/dependencies-msvc2022-fr823/binary-cache,read;files,' + str(paths['binary-cache']) + ',readwrite', '--disable-metrics']
    write(out / 'command.json', dict(command=cmd, working_directory=str(c / 'profile'), VCPKG_MAX_CONCURRENCY=2, all_build_install_downloads_and_cache_on_D=True, builtin_baseline='1577f17ee57f42a0ef6d75bbb82cb37d0b76d7e8', vcpkg_code_head=head))
    batch = out / 'install.cmd'
    batch.write_text('\r\n'.join(['@echo off', 'setlocal DisableDelayedExpansion', 'set VSCMD_SKIP_SENDTELEMETRY=1', 'call ' + subprocess.list2cmdline([str(vs / 'VC/Auxiliary/Build/vcvars64.bat')]), 'if not "%errorlevel%"=="0" exit /b 11', 'set VCPKG_ROOT=C:\\vcpkg', 'set VCPKG_MAX_CONCURRENCY=2', 'set CMAKE_BUILD_PARALLEL_LEVEL=2', 'set VCPKG_DOWNLOADS=' + str(paths['downloads']), 'set VCPKG_VISUAL_STUDIO_PATH=' + str(vs), subprocess.list2cmdline(cmd), 'exit /b %errorlevel%']) + '\r\n', encoding='ascii', newline='')
    back = file_record(Path(backend.__file__))
    manifest = dict(schema_version=2, windows_source_root=str(sdk), source_closure=closure, executable=file_record(Path(os.environ['COMSPEC'])), app_ini=file_record(batch), compiler=file_record(cl), resolved_libraries=[], loaded_process_files=None, windows_backend=back, build_flags=dict(role='private_vcpkg_dependency_install', parallelism=2, ASan=False, windows_backend_sha256=back['sha256']), loader_environment={key: os.environ.get(key) for key in ['PATH', 'QT_PLUGIN_PATH', 'QT_QPA_PLATFORM']})
    manifest['runtime_identity'] = runtime_content_identity(manifest)
    manifest['runtime_fingerprint'] = digest_json(manifest['runtime_identity'])
    write(out / 'runtime.json', manifest)
    last = [0]

    def monitor(_):
        if time.monotonic() - last[0] < 30:
            return
        last[0] = time.monotonic()
        free = shutil.disk_usage(deps).free
        size = sum((f.stat().st_size for f in deps.rglob('*') if f.is_file()))
        write(out / 'disk-progress.json', dict(free_bytes=free, own_dependency_bytes=size))
        assert free > 36 * 1024 ** 3 and size < 64 * 1024 ** 3, 'private_dependency_disk_budget'
    result = execute(manifest, ['/d', '/c', str(batch)], c / 'profile', out / 'process', memory_bytes=8 * 1024 ** 3, maximum_processes=64, maximum_wall_seconds=21600, lock_file=base / 'locks/worker.lock', monitor=monitor)
    write(out / 'process-result.json', result)
    assert result['execution'] == 'completed' and result['validity'] == 'valid' and result['all_processes_closed']
    assert _source_snapshot(actor, 'd8415831ee80e8ef557bd3de8c4c77121fc6db0e') == before and source_closure(sdk) == closure and (git(vcpkg, 'rev-parse', 'HEAD').decode().strip() == head) and (git(vcpkg, 'status', '--porcelain', '--untracked-files=no') == status)
    assert tools == {name: file_record(Path(name)) for name in tools}
    write(out / 'source-after.json', before)
    installed = paths['installed']
    record = file_record(installed / 'vcpkg/status')
    write(out / 'installed-status.json', record)
    write(out / 'terminal.json', dict(execution='completed', validity='valid', installed_dependencies=str(installed), installed_status=record, compiler=tools[str(cl)], vcpkg_code_head=head, all_dependency_outputs_on_D=True, SDK_source_unchanged=True, new_scientific_model_calculation=False, scientific_verdict=None))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc(), scientific_verdict=None))
    raise
