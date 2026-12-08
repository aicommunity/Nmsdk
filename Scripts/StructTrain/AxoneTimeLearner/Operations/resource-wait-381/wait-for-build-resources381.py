"""Wait for free memory, then register the immutable first build380 exactly once.

No foreign process, P6 job, fence, source, compiler option or build limit is
changed. This watcher does not compile or adopt the target builder's Job.
"""
import ast
import ctypes
import hashlib
import importlib.util
import json
import os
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
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'resource-wait381-source-01'
OWNER = C/'resource-wait381-owner-01'
OUT = C/'resource-wait381-output-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path = Path(path)
    assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value, mutable=False):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
    assert len(raw) <= 1024**2
    if mutable:
        temp = Path(str(path)+'.tmp')
        temp.write_bytes(raw)
        os.replace(temp, path)
    else:
        with Path(path).open('xb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())


def git(repository, *arguments):
    done = subprocess.run([str(GIT), '-C', str(repository), '--work-tree='+str(repository), *arguments],
                           capture_output=True, creationflags=0x08000000)
    assert done.returncode == 0, done.stderr.decode(errors='replace')
    return done.stdout


def declaration():
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']
        assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                                   stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
    for row in own['files']:
        path = OWN/row['name']
        assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        assert path.read_bytes() == git(CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
        if path.suffix == '.py':
            ast.parse(path.read_bytes())
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    assert git(CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_memory_wait_first_build_dispatch_protocol' and policy['schema_version'] == 1
    assert policy['limits'] == dict(memory_bytes=512*1024**2, maximum_processes=8, maximum_wall_seconds=86400)
    assert policy['required_available_memory_bytes'] == 10*1024**3
    assert policy['required_free_disk_bytes'] == 33*1024**3
    assert policy['maximum_wait_seconds'] == 84600 and policy['interval_seconds'] == 15
    assert policy['target_task'] == 'AX380-Joint-Cal-Own-Feedback-Build-n15-01'
    assert policy['target_source_root'] == '9475c9f5406d809cd0c29889cdd97baacafb2674'
    assert policy['foreign_processes_may_be_modified'] is False
    return own, policy


def resources():
    class Memory(ctypes.Structure):
        _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong)]+[
            (name, ctypes.c_ulonglong) for name in
            ('total', 'available', 'page_total', 'page_available', 'virtual_total', 'virtual_available', 'extended')]
    value = Memory()
    value.length = ctypes.sizeof(value)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(Memory)]
    assert kernel.GlobalMemoryStatusEx(ctypes.byref(value))
    return dict(total_physical_bytes=value.total, available_physical_bytes=value.available,
                disk_free_bytes=shutil.disk_usage(D).free)


def target(policy):
    folder = Path(policy['target_source_directory'])
    assert record(folder/'source.json') == policy['target_source_record']
    descriptor = read(folder/'source.json')
    assert descriptor['root_commit'] == policy['target_source_root']
    sys.path.insert(0, str(folder))
    spec = importlib.util.spec_from_file_location('immutable_build380_for_preflight', folder/'build-arbor-runtime380.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    own, original = module.declaration()
    assert own == descriptor and original['limits'] == dict(memory_bytes=6*1024**3, maximum_processes=16, maximum_wall_seconds=7200)
    assert original['compiler_auxiliary_wait_seconds'] == 1800
    for name in ('proof', 'owner', 'inputs'):
        module.bound(original['accepted_base_extension'][name])
    old_argv, old_worker = sys.argv, module.worker
    try:
        sys.argv = [str(module.__file__), '--worker']
        module.worker = lambda: 17
        assert module.main() == 17
    finally:
        sys.argv, module.worker = old_argv, old_worker
    arguments = ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                 str(folder/'Register-AxoneOwnedPipeline.ps1'), '-SourceDirectory', str(folder),
                 '-Entry', 'build-arbor-runtime380.py', '-TaskName', policy['target_task']]
    return folder, arguments


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_memory_wait_first_build_dispatch', complete=False,
                 models_executed=False, compiler_executed_by_this_watcher=False,
                 foreign_processes_modified=False, target_builder_adopted=False,
                 target_build_accepted=False, full_P8_accepted=False)
    try:
        own, policy = declaration()
        folder, arguments = target(policy)
        result = subprocess.run(arguments+['-ValidateOnly'], capture_output=True, creationflags=0x08000000)
        save(OUT/'target-preflight.json', dict(returncode=result.returncode,
             stdout=result.stdout.decode('utf-8-sig', errors='replace'), stderr=result.stderr.decode(errors='replace'),
             target_main_dispatch_spy=True, compiler_executed=False))
        assert result.returncode == 0
        started = time.monotonic()
        while True:
            current = resources()
            ready = (current['available_physical_bytes'] >= policy['required_available_memory_bytes']
                     and current['disk_free_bytes'] >= policy['required_free_disk_bytes'])
            save(OUT/'progress.json', dict(phase='waiting_for_memory_without_touching_foreign_processes',
                 elapsed_seconds=time.monotonic()-started, ready=ready, **current), mutable=True)
            if ready:
                break
            if time.monotonic()-started >= policy['maximum_wait_seconds']:
                raise RuntimeError('bounded_resource_wait_expired_no_compiler_started')
            time.sleep(policy['interval_seconds'])
        # The old source, compiler options and target's own 8GiB admission stay
        # unchanged; this queue requires 10GiB as extra handoff margin.
        assert record(folder/'source.json') == policy['target_source_record']
        claim = dict(target_task=policy['target_task'], target_root=policy['target_source_root'],
                     target_source_record=policy['target_source_record'], resources=current,
                     automatic_retry_allowed=False, watcher_root=own['root_commit'])
        save(OUT/'first-dispatch-claim.json', claim)
        done = subprocess.run(arguments, capture_output=True, creationflags=0x08000000)
        save(OUT/'registration-result.json', dict(returncode=done.returncode,
             stdout=done.stdout.decode('utf-8-sig', errors='replace'), stderr=done.stderr.decode(errors='replace')))
        assert done.returncode == 0
        state.update(complete=True, producer_root=own['root_commit'], target_task_registered=True,
                     target_root=policy['target_source_root'], resource_wait_seconds=time.monotonic()-started,
                     target_source_record=policy['target_source_record'])
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_memory_wait_dispatch_owner', complete=False, target_build_accepted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'resource-wait381-job-01', memory_bytes=512*1024**2,
                         maximum_processes=8, maximum_wall_seconds=86400) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = (job['execution'] == 'completed' and job['validity'] == 'valid'
                and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']
                and read(OUT/'verification.json')['complete'])
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
