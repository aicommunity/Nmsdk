"""Compile the full accounted310 production TU and list IDs; never run test bodies."""
import ctypes
import os
from pathlib import Path
import socket
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN = C/'native-extension373-source-01'
OWNER = C/'native-extension373-owner-01'
OUT = D/'Reviews/native-extension373-build-01'
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''),
                  GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import build, git, read, record, save
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def worker():
    state = dict(kind='axone_native_test_extension_build_worker', complete=False,
                 actual_cold_import_executed=False, test_bodies_executed=False)
    try:
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        assert kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x4000)
        own = read(OWN/'source.json')
        assert record(__file__) == own['entry_record']
        for row in own['packs']:
            path = OWN/row['name']
            assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
            import subprocess
            with path.open('rb') as stream:
                done = subprocess.run([str(GIT), '-C', str(CACHE/row['repository_path']),
                                       'index-pack', '--stdin'], stdin=stream, capture_output=True,
                                      creationflags=0x08000000)
            assert done.returncode == 0, done.stderr.decode(errors='replace')
        assert git(GIT, CACHE, 'show', own['root_commit']+':'+own['workspace_path']) == Path(__file__).read_bytes()
        assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
        for collection, repository, commit in (('files', CACHE, own['root_commit']),
                                                ('bin_files', CACHE/'Bin', own['bin_commit'])):
            for row in own[collection]:
                path = OWN/row['name']
                assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
                assert git(GIT, repository, 'show', commit+':'+row['workspace_path']) == path.read_bytes()
        policy = read(OWN/'protocol.json')
        assert policy['limits'] == dict(memory_bytes=6*1024**3, maximum_processes=16,
                                        maximum_wall_seconds=7200)
        assert policy['test_bodies_allowed'] is False and policy['training_allowed'] is False
        gate = policy['compiler_lifecycle_qualification']
        for key in ('proof','owner'):
            reference = gate[key]
            assert record(reference['path']) == {k:reference[k] for k in ('bytes','sha256')}
        proof = read(gate['proof']['path']);owner = read(gate['owner']['path']);job = owner['owned_job']
        assert proof['complete'] and owner['complete'] and job['execution'] == 'completed' and job['validity'] == 'valid'
        assert job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']
        assert proof['source_tests'] == dict(tests_run=11,failures=0,errors=0,skipped=0)
        assert proof['real_controlled_fault_closed_naturally'] and proof['original_fault_preserved_after_auxiliary_drain']
        for name,reference in gate['source_records'].items():
            assert record(OWN/name) == reference
        assert 'compiler_environment_record' in policy and 'retained_preparation' not in policy
        state = build(own, policy, OUT, GIT, CACHE, source_closure)
    except Exception:
        state['error'] = traceback.format_exc()
        OUT.mkdir(exist_ok=True)
    state['finished'] = True
    save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_native_test_extension_build_owner', complete=False,
                 actual_cold_import_executed=False, test_bodies_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D/'Reviews/native-extension373-build-job-01',
                         memory_bytes=6*1024**3, maximum_processes=16,
                         maximum_wall_seconds=7200) as child:
            job = child.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = (read(OUT/'verification.json')['complete'] is True and
                job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
                job['all_processes_closed'] and not job['descendants_terminated'])
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
