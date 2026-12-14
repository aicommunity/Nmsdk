"""Read retained source and zero-return syntax results; never repeat a compiler."""
import ast
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'interleaved-startup305-admission-source-01'
OWNER = C / 'interleaved-startup305-admission-owner-01'
OUT = D / 'Reviews/interleaved-startup305-admission-01'
PRIOR = D / 'Reviews/interleaved-startup305-source-03'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
os.environ['GIT_NO_LAZY_FETCH'] = '1'
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def small(path):
    assert 0 < Path(path).stat().st_size <= 1024**2
    return json.loads(Path(path).read_bytes())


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


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_interleaved_startup305_retained_syntax_admission', finished=False, complete=False,
                 models_executed=False, compiler_repeated=False, original_owner_accepted=False,
                 full_sdk_compiled=False, native_tests_executed=False, full_P8_accepted=False)
    inputs = []

    def document(path):
        value = small(path)
        inputs.append(dict(path=str(path), **record(path)))
        return value

    try:
        own = small(OWN / 'source.json')
        assert record(__file__) == own['entry_record']
        package = own['pack']
        path = C / package['name']
        assert record(path) == {k: package[k] for k in ('bytes', 'sha256')}
        with path.open('rb') as f:
            done = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'], stdin=f,
                                  capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
        assert git(CACHE, 'show', own['root_commit'] + ':' + own['workspace_path']) == Path(__file__).read_bytes()
        ast.parse(Path(__file__).read_bytes())
        owner = document(C / 'interleaved-startup305-owner-03/result.json')
        job = document(D / 'Reviews/interleaved-startup305-job-03/result.json')
        proof = document(PRIOR / 'verification.json')
        observer_owner = document(C / 'interleaved-startup305-observer-owner-01/result.json')
        observer = document(C / 'interleaved-startup305-observer-01/verification.json')
        assert owner['finished'] and owner['owned_job'] == job and job['all_processes_closed']
        assert proof['finished'] and proof['complete'] and observer_owner['finished'] and observer_owner['complete']
        assert natural(observer_owner['owned_job']) and observer['finished'] and observer['complete']
        assert not observer['processes_stopped'] and not observer['compiler_repeated']
        held = {row['pid']: row for row in observer['held_processes']}
        assert 16704 in held and held[16704]['creation_filetime'] == '134410921895403660'
        assert held[16704]['same_handle_exit_times'] == job['process_times']
        if natural(job):
            assert owner['complete']
        else:
            assert not owner['complete'] and job['execution'] == 'descendants_remaining'
            assert job['returncode'] == 0 and job['descendants_terminated'] and job['validity'] == 'valid'
            assert job['descendants_at_main_exit'] and set(job['descendants_at_main_exit']) <= set(held)
            for pid in job['descendants_at_main_exit']:
                row = held[pid]
                assert Path(row['executable']).name.lower() in ('vctip.exe', 'mspdbsrv.exe', 'conhost.exe')
                assert row['job_membership_verified']
                assert int(row['same_handle_exit_times']['exit_filetime']) >= int(job['process_times']['exit_filetime'])
        assert proof['source_root'] == 'ff032d4a6919980f15bb0c12d5da19d72a519651'
        assert proof['pulse_source_commit'] == '20ba64b25c398c3c7c57d77d3eebcd8b6073463e'
        assert proof['bin_commit'] == 'd4a63c589d31e4d0567f51b0f9e5e84e45b6551b'
        assert proof['interleaved_fixture_count'] == 26 and proof['retained_interleaved_fixture_count'] == 22
        assert proof['actual_translation_units_syntax_checked'] == 2 and proof['all_five_sdks_unchanged']
        before = {name: source_closure(SDK.parent / name)
                  for name in ('2d04abb4', '4429c5d8', '3fad7436', '732244a2', 'ce7def2e')}
        for row in proof['source_records']:
            workspace = row['workspace_path']
            path = PRIOR / 'source' / workspace
            assert record(path) == {k: row[k] for k in ('bytes', 'sha256')}
            repo, commit, name = CACHE, proof['source_root'], workspace
            if workspace.startswith('Libraries/Nmsdk-PulseLib/'):
                repo, commit, name = CACHE / 'Libraries/Nmsdk-PulseLib', proof['pulse_source_commit'], workspace[len('Libraries/Nmsdk-PulseLib/'):]
            elif workspace.startswith('Bin/'):
                repo, commit, name = CACHE / 'Bin', proof['bin_commit'], workspace[4:]
            elif workspace.endswith('/qualify-bank-feedback-285.py'):
                commit = '4860e3b1db0ddcc8705e8ba00d5b626109b4389d'
            assert git(repo, 'show', commit + ':' + name) == path.read_bytes()
        assert len(proof['syntax']) == 2
        for result in proof['syntax']:
            assert result['returncode'] == 0 and '/Zs' in result['arguments']
            assert record(result['compiler']['path']) == {k: result['compiler'][k] for k in ('bytes', 'sha256')}
            folder = PRIOR / Path(result['workspace_path']).stem
            assert document(folder / 'syntax.json') == result
            for key, name in (('stdout', 'stdout.log'), ('stderr', 'stderr.log'), ('response', 'syntax.rsp')):
                assert record(folder / name) == result[key]
            assert not any(path.suffix.lower() in ('.obj', '.pdb', '.exe') for path in folder.iterdir())
        assert before == {name: source_closure(SDK.parent / name) for name in before}
        assert all(record(row['path']) == {k: row[k] for k in ('bytes', 'sha256')} for row in inputs)
        state.update(complete=True, producer_root=own['root_commit'], inputs=inputs,
                     actual_zero_return_syntax_units=2, retained_interleaved_fixture_count=22,
                     new_native_tests=proof['new_native_tests'], all_five_sdks_unchanged=True,
                     residual_identities_and_exit_times_captured=True,
                     scope='retained_source_and_two_syntax_outputs_not_original_job_acceptance')
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = small(OWN / 'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_interleaved_startup305_admission_owner', finished=False, complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D / 'Reviews/interleaved-startup305-admission-job-01',
                         memory_bytes=1024**3, maximum_processes=16, maximum_wall_seconds=1800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        state['verification'] = dict(path=str(OUT / 'verification.json'), **record(OUT / 'verification.json'))
        assert natural(job) and small(OUT / 'verification.json')['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
