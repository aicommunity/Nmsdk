"""Finite read-only admission of retained syntax results, never a compiler retry."""
import ast
import hashlib
import json
import os
import socket
import subprocess
import sys
import traceback
from pathlib import Path

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C / 'bank-feedback285-admission-source-02'
OWNER = C / 'bank-feedback285-admission-owner-02'
REVIEW = D / 'Reviews/bank-feedback285-admission-02'
PRIOR = D / 'Reviews/bank-feedback285-source-03'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
sys.path.insert(0, str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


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


def worker():
    REVIEW.mkdir(exist_ok=False)
    state = dict(kind='axone_bank_feedback_finite_syntax_admission', finished=False, complete=False,
                 models_executed=False, compiler_repeated=False, original_owner_accepted=False,
                 unknown_auxiliary_identity_resolved=False, physical_hypothesis_verified=False,
                 full_SDK_compiled=False, native_tests_executed=False, full_P8_accepted=False)
    inputs = []

    def document(path):
        result = small(path)
        inputs.append(dict(path=str(path), **record(path)))
        return result

    try:
        manifest = small(OWN / 'source.json')
        assert record(__file__) == manifest['entry_record']
        pack = C / manifest['pack']['name']
        assert record(pack) == {k: manifest['pack'][k] for k in ('bytes', 'sha256')}
        with pack.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'],
                                  stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
        assert git(CACHE, 'show', manifest['root_commit'] + ':' + manifest['workspace_path']) == Path(__file__).read_bytes()
        ast.parse(Path(__file__).read_bytes())
        owner = document(C / 'bank-feedback285-owner-03/result.json')
        job = document(D / 'Reviews/bank-feedback285-job-03/result.json')
        proof = document(PRIOR / 'verification.json')
        assert owner['finished'] and not owner['complete'] and owner['owned_job'] == job
        assert job['all_processes_closed'] and job['descendants_terminated'] and job['returncode'] == 1
        assert job['execution'] == 'descendants_remaining' and job['descendants_at_main_exit'] == [16672]
        assert proof['finished'] and not proof['complete'] and proof['other_job_members_before_exit'] == [5608, 16672]
        assert 'assert not remaining' in proof['error'] and proof['conditions_checked'] == 12 and proof['cpp_namespace_files'] == 615
        assert proof['source_root'] == '4530f598552b7e940df2fcd422108cdc9efe03a1'
        assert proof['input_bin_commit'] == 'f89e1e6380397e0a215de0a2dd189cd0517cf101'
        before = source_closure(SDK)
        assert before['root']['head'] == '2d04abb47fb0feca0782f0986bd7c254aa43c8aa'
        assert all(r['status'] == '' and ('recorded_gitlink' not in r or r['head'] == r['recorded_gitlink']) for r in before.values())
        for row in proof['source_records'] + proof['config_records']:
            path = PRIOR / 'source' / row['workspace_path']
            assert record(path) == {k: row[k] for k in ('bytes', 'sha256')}
            is_bin = row['workspace_path'].startswith('Bin/')
            repo = CACHE / 'Bin' if is_bin else CACHE
            commit = proof['input_bin_commit'] if is_bin else proof['source_root']
            name = row['workspace_path'][4:] if is_bin else row['workspace_path']
            assert git(repo, 'show', commit + ':' + name) == path.read_bytes()
        context = proof['actual_command_context']
        for key in ('cache', 'build_ninja', 'ninja'):
            row = context[key]
            assert record(row['path']) == {k: row[k] for k in ('bytes', 'sha256')}
        assert record(PRIOR / 'retained-ninja-commands.txt') == context['printed_commands']
        assert len(proof['syntax']) == 2
        units = set()
        for result in proof['syntax']:
            assert result['returncode'] == 0
            units.add(result['workspace_path'])
            assert '/Zs' in result['arguments']
            compiler = result['compiler']
            assert record(compiler['path']) == {k: compiler[k] for k in ('bytes', 'sha256')}
            folder = PRIOR / Path(result['workspace_path']).stem
            assert document(folder / 'syntax.json') == result
            for name in ('stdout', 'stderr', 'response'):
                path = folder / ('syntax.rsp' if name == 'response' else name + '.log')
                assert record(path) == result[name]
            assert not any(p.suffix.lower() in ('.obj', '.pdb', '.exe') for p in folder.iterdir())
        assert units == {'Tests/Integration/Libraries/Test_PulseLib_AxoneManagedTraining.cpp',
                         'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'}
        assert source_closure(SDK) == before
        assert all(record(r['path']) == {k: r[k] for k in ('bytes', 'sha256')} for r in inputs)
        state.update(complete=True, producer_root=manifest['root_commit'], inputs=inputs,
                     actual_zero_return_syntax_units=2, conditions_checked=12,
                     original_files_and_SDK_unchanged=True, original_closed_residual_pid=16672,
                     earlier_job_members_before_main_exit=[5608, 16672],
                     residual_executable_identity='unknown_not_captured_before_closure',
                     scope='retained_source_config_and_two_syntax_outputs_only_not_original_job_acceptance')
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
    state = dict(kind='axone_bank_feedback_finite_admission_owner', finished=False, complete=False, models_executed=False)
    save(OWNER / 'initial.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D / 'Reviews/bank-feedback285-admission-job-02', memory_bytes=1024**3,
                         maximum_processes=16, maximum_wall_seconds=1800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        proof = small(REVIEW / 'verification.json')
        state['verification'] = dict(path=str(REVIEW / 'verification.json'), **record(REVIEW / 'verification.json'))
        assert job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
        assert job['all_processes_closed'] and not job['descendants_terminated'] and proof['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
